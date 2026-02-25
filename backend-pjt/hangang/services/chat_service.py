# backend-pjt/hangang/services/chat_service.py

# 검색 화면에서는 Elasticsearch의 키워드 검색을 사용하고,
# 챗봇에서는 공원 설명 문서를 벡터화해 Elasticsearch에 저장한 뒤
# 질문과 의미적으로 유사한 문서를 검색해 LLM의 context로 사용하는
# RAG 구조를 구현

# 사용자 행동 로그는 별도의 embedding으로 관리해
# 추천 결과에만 개인화를 적용

import json
import os
import time
import numpy as np
from django.db import connection

from elasticsearch import Elasticsearch
from openai import OpenAI

from hangang.models import Park
from hangang.services.embedding import embed_query
from hangang.services.park_score_service import calculate_park_score
from hangang.services.personalization import compute_user_preference
from hangang.services.chat_log_service import log_chat_query, log_chat_recommendations


# ======================================================
# Clients
# ======================================================
es = Elasticsearch(["http://elasticsearch:9200"])

client = OpenAI(
    api_key=os.getenv("GMS_KEY"),
    base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1",
)


# ======================================================
# Helpers
# ======================================================

def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    if a is None or b is None:
        return 0.0
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def _find_park_mentioned_in_query(query: str):
    """
    질문에서 공원명을 직접 찾는다.
    - 공백 제거 포함 비교
    """
    q = (query or "").replace(" ", "")
    if not q:
        return None

    # Park 테이블의 이름들을 순회 (개수가 적으면 OK)
    # 많으면 캐싱 고려
    for name in Park.objects.values_list("name", flat=True):
        if name and name.replace(" ", "") in q:
            return name
    return None

# 일반 검색 (키워드 검색, 벡터 사용 x)
def get_candidate_parks(query: str, size: int = 8):
    """
    ES 기반 후보 공원 추출
    """
    res = es.search(
        index="hangang",
        body={"query": {"match": {"name": query}}, "size": size},
    )
    names = [h["_source"]["name"] for h in res["hits"]["hits"]]
    return names


def get_realtime_rows(park_names):
    """
    citydata_processed에서 실시간 데이터 조회 → dict list
    """
    if not park_names:
        return []

    placeholders = ",".join(["%s"] * len(park_names))
    sql = f"""
      SELECT *
      FROM citydata_processed
      WHERE place_name IN ({placeholders})
    """
    with connection.cursor() as c:
        c.execute(sql, park_names)
        columns = [col[0] for col in c.description]
        return [dict(zip(columns, r)) for r in c.fetchall()]


def _build_payload(rows, user_vec):
    """
    score 계산은 calculate_park_score 사용 + 개인화 bonus
    """
    payload = []
    context = []

    # Park embedding 매핑 (N+1 방지)
    park_map = {
        p.name: p for p in Park.objects.filter(name__in=[r.get("place_name") for r in rows])
    }

    for row in rows:
        score_data = calculate_park_score(row)  # {"score":..., "breakdown":...} 전제
        base_score = int(score_data.get("score", 0) or 0)

        personalization_bonus = 0
        park = park_map.get(row.get("place_name"))
        if user_vec is not None and park and park.embedding:
            park_vec = np.array(park.embedding, dtype=float)
            sim = _cosine(user_vec, park_vec)
            # 보너스는 최대 +10 정도로 제한(과도한 점프 방지)
            personalization_bonus = int(max(0, min(10, round(sim * 10))))

        final_score = int(max(0, min(100, base_score + personalization_bonus)))

        payload.append({
            "name": row.get("place_name"),
            "final_score": final_score,
            "scores": {
                **(score_data.get("breakdown") or {}),
                "personalized": personalization_bonus,
            },
            "reason": (
                "최근 활동(조회/클릭/추천)을 반영해 우선 추천합니다."
                if personalization_bonus > 0
                else "실시간 환경 지표를 기준으로 추천합니다."
            ),
        })

        context.append(
            f"{row.get('place_name')}: "
            f"혼잡도 {row.get('live_congestion_level')}, "
            f"기온 {row.get('temperature')}도, "
            f"인구 {row.get('live_population_min')}~{row.get('live_population_max')}"
        )

    return payload, context

# RAG
def retrieve_documents_for_rag(query: str, k: int = 2):
    # embed_query는 이제 "list[float]"를 반환
    q_vec = embed_query(query)

    res = es.search(
        index="hangang",
        body={
            "size": k,
            # knn: 의미 유사도
            "knn": {
                "field": "embedding",
                "query_vector": q_vec,
                "k": k,
                "num_candidates": 50
            },
            "_source": ["content"]
        }
    )

    docs = []
    for h in res["hits"]["hits"]:
        text = h["_source"].get("content", "")
        if text:
            docs.append(text[:300])
    return docs




def _force_order_question1_plus_reco2(query_park_name, payload):
    """
    요구사항: 질문 공원 카드 1개 + 추천 2개 (총 3개)
    - query_park_name이 payload에 있으면 그걸 0번으로
    - 나머지 2개는 final_score 상위에서 선택(중복 제거)
    """
    if not payload:
        return []

    # 점수 내림차순 정렬
    sorted_payload = sorted(payload, key=lambda x: int(x.get("final_score", 0) or 0), reverse=True)

    if query_park_name:
        primary = None
        rest = []
        for p in sorted_payload:
            if p.get("name") == query_park_name and primary is None:
                primary = p
            else:
                rest.append(p)

        if primary:
            # 나머지 2개 채우기
            out = [primary]
            for p in rest:
                if len(out) >= 3:
                    break
                out.append(p)
            return out[:3]

    # 질문 공원이 없으면 그냥 상위 3개
    return sorted_payload[:3]


# ======================================================
# Public APIs
# ======================================================
def run_chat(query, user=None):
    """
    단발 응답
    """
    # 1) 질문 로그 저장
    log_chat_query(user, query)

    # 2) 사용자 벡터
    user_vec = compute_user_preference(user)

    # 3) 질문 공원 찾기
    query_park_name = _find_park_mentioned_in_query(query)

    # 4) 후보 공원 구성
    candidates = []

    # 질문 공원이 있으면 최우선 후보로 추가
    if query_park_name:
        candidates.append(query_park_name)

    # ES 후보 추가
    candidates += get_candidate_parks(query, size=8)

    # 중복 제거(순서 유지)
    seen = set()
    candidates = [x for x in candidates if x and not (x in seen or seen.add(x))]

    # 최소 후보 보정
    if not candidates:
        candidates = ["이촌한강공원"]

    # 5) 실시간 rows
    rows = get_realtime_rows(candidates)

    # 6) payload + context
    payload, context = _build_payload(rows, user_vec)

    # 7) 질문 1 + 추천 2 강제
    payload = _force_order_question1_plus_reco2(query_park_name, payload)

    # 8) 추천 로그 저장
    log_chat_recommendations(user, query, payload)

    rag_docs = retrieve_documents_for_rag(query)

    rag_context = "\n".join(
        f"- {doc}" for doc in rag_docs if doc
    )

    # 9) RAG 프롬프트
    personalization_hint = "사용자 활동 로그가 부족해 개인화는 약하게 반영했습니다."
    if user_vec is not None:
        personalization_hint = "사용자의 최근 조회/클릭/추천 로그를 바탕으로 개인화를 반영했습니다."

    # 추천 카드 요약
    card_context = "\n".join(
        f"- {p['name']}: {p['final_score']}점 "
        f"(혼잡 {p['scores'].get('congestion')}, "
        f"기온 {p['scores'].get('temperature')}), "
        f"이유: {p['reason']}"
        for p in payload
    )

    prompt = f"""
너는 한강공원 안내 전문가야.

[참고 문서]
{rag_context}

[실시간 정보]
{chr(10).join(context)}

[추천 카드 정보]
{card_context}

[개인화 힌트]
{personalization_hint}

규칙:
- 추천 카드에 나온 공원만 언급
- 카드 순서대로 설명
- 각 공원당 1문장 이내
- 전체 3~4문장
- 사용자가 질문한 공원이 있으면 첫 번째로 설명

질문: {query}
"""

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    return {
        "answer": completion.choices[0].message.content,
        "parks": payload,
    }


def stream_chat(query, user=None):
    """
    스트리밍(SSE) generator
    """
    # 1) 질문 로그 저장
    log_chat_query(user, query)

    # 2) 사용자 벡터
    user_vec = compute_user_preference(user)

    # 3) 질문 공원 찾기
    query_park_name = _find_park_mentioned_in_query(query)

    # 4) 후보 공원 구성
    candidates = []
    if query_park_name:
        candidates.append(query_park_name)

    candidates += get_candidate_parks(query, size=8)

    seen = set()
    candidates = [x for x in candidates if x and not (x in seen or seen.add(x))]

    if not candidates:
        candidates = ["이촌한강공원"]

    # 5) 실시간 rows
    rows = get_realtime_rows(candidates)

    # 6) payload + context
    payload, context = _build_payload(rows, user_vec)

    # 7) 질문 1 + 추천 2 강제
    payload = _force_order_question1_plus_reco2(query_park_name, payload)

    # 8) 추천 로그 저장
    log_chat_recommendations(user, query, payload)
    
    rag_docs = retrieve_documents_for_rag(query)

    rag_context = "\n".join(
        f"- {doc}" for doc in rag_docs if doc
    )

    personalization_hint = "사용자 활동 로그가 부족해 개인화는 약하게 반영했습니다."
    if user_vec is not None:
        personalization_hint = "사용자의 최근 조회/클릭/추천 로그를 바탕으로 개인화를 반영했습니다."

    card_context = "\n".join(
        f"- {p['name']}: 점수 {p['final_score']}점, 이유: {p['reason']}"
        for p in payload
    )

    prompt = f"""
너는 한강공원 안내 전문가야.

[참고 문서]
{rag_context}

[실시간 정보]
{chr(10).join(context)}

[추천 카드 정보]
{card_context}

[개인화 힌트]
{personalization_hint}

규칙:
- 추천 카드에 나온 공원만 언급
- 카드 순서대로 설명
- 각 공원당 1문장 이내
- 전체 3~4문장
- 사용자가 질문한 공원이 있으면 그 공원을 먼저 설명

질문: {query}
"""


    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        stream=True,
    )

    def generator():
        for chunk in completion:
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                yield json.dumps({"token": content}, ensure_ascii=False)
                time.sleep(0.01)

        yield json.dumps({"parks": payload}, ensure_ascii=False)

    return generator()

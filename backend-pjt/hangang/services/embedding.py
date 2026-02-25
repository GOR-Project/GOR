# backend-pjt/hangang/services/embedding.py

import numpy as np
import os
from hangang.models import SearchLog, ParkViewLog
from openai import OpenAI

VECTOR_DIM = 1536

def get_client():
    return OpenAI(
        api_key=os.getenv("GMS_KEY"),
        base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1"
    )

# 문서용
def embed_document(text: str) -> list[float]:
    client = get_client()
    res = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    # 순수 float list
    return [float(x) for x in res.data[0].embedding]

# 질문용
def embed_query(query: str) -> list[float]:
    client = get_client()
    res = client.embeddings.create(
        model="text-embedding-3-small",
        input=query
    )
    # ES에 넣을 때 안전한 순수 float list
    return [float(x) for x in res.data[0].embedding]

def embed_query_np(query: str) -> np.ndarray:
    # 유사도 계산 등 numpy가 필요하면 이 함수 사용
    return np.asarray(embed_query(query), dtype=float)

def compute_user_profile(user):
    vectors = []

    # ① 공원 조회 로그 (행동 → 가장 강한 신호)
    view_vectors = []
    for log in ParkViewLog.objects.filter(user=user):
        if log.park.embedding:
            view_vectors.append(np.array(log.park.embedding))

    if view_vectors:
        vectors.append(0.7 * np.mean(view_vectors, axis=0))

    # ② 검색 로그 (의도 → 보조 신호)
    search_vectors = []
    for log in SearchLog.objects.filter(user=user):
        search_vectors.append(embed_query(log.query))

    if search_vectors:
        vectors.append(0.3 * np.mean(search_vectors, axis=0))

    if not vectors:
        return np.zeros(1536).tolist()

    return np.sum(vectors, axis=0).tolist()

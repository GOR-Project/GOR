# hangang/services/recommend_service.py

from django.db import connection
from hangang.services.park_score_service import calculate_park_score
from elasticsearch import Elasticsearch

es = Elasticsearch(["http://elasticsearch:9200"])


# ======================================================
# 오늘의 추천 TOP 3
# ======================================================
def get_today_recommendations():
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                p.id,
                p.name,
                p.image_url,
                c.live_congestion_level,
                c.temperature,
                c.live_population_min,
                c.live_population_max
            FROM citydata_processed c
            JOIN hangang_park p
              ON c.place_name = p.name
        """)
        rows = cursor.fetchall()

    recommendations = []

    for park_id, name, image, congestion, temp, pop_min, pop_max in rows:
        # 🔵 점수 계산은 단일 서비스 사용
        score_data = calculate_park_score({
            "live_congestion_level": congestion,
            "temperature": temp,
            "live_population_min": pop_min,
            "live_population_max": pop_max,
        })

        score = score_data["score"]
        breakdown = score_data["breakdown"]

        # 🔵 설명 문구만 여기서 생성
        reasons = []

        if breakdown["congestion"] >= 80:
            reasons.append("현재 혼잡도가 낮아요")
        elif breakdown["congestion"] >= 60:
            reasons.append("적당히 여유로운 분위기예요")

        if breakdown["temperature"] >= 80:
            reasons.append("오늘 기온이 산책하기 좋아요")

        if breakdown["population"] >= 70:
            reasons.append("인구 밀도가 안정적이에요")

        if not reasons:
            reasons.append("전반적으로 균형 잡힌 환경이에요")

        recommendations.append({
            "park_id": park_id,
            "name": name,
            "image": image,
            "score": score,
            "score_breakdown": breakdown, # (확장 대비)
            "reasons": reasons
        })

    # 🔵 점수 기준 정렬
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    return recommendations[:3]


# ======================================================
# 유사 공원
# ======================================================
def get_similar_parks(park_id):
    sql = """
        SELECT id, name, image_url
        FROM hangang_park
        ORDER BY embedding <-> (
            SELECT embedding FROM hangang_park WHERE id=%s
        )
        LIMIT 5;
    """

    with connection.cursor() as cursor:
        cursor.execute(sql, [park_id])
        rows = cursor.fetchall()

    return [
        {"id": r[0], "name": r[1], "image": r[2]}
        for r in rows
    ]


# ======================================================
# 검색 / 자동완성
# ======================================================
def autocomplete(query, size=5):
    if not query:
        return []

    body = {
        "size": size,
        "_source": ["name"],
        "track_total_hits": False,
        "terminate_after": size,
        "query": {
            "match": {
                "name.autocomplete": {
                    "query": query,
                    "operator": "or"
                }
            }
        }
    }

    res = es.search(index="hangang", body=body)
    return [h["_source"]["name"] for h in res["hits"]["hits"]]



def search(query, size=10):
    body = {
        "size": size,
        "query": {
            "multi_match": {
                "query": query,
                "fields": [
                    "name^5",
                    "name.autocomplete^3",
                    "content"
                ],
                "type": "best_fields",
                "fuzziness": "AUTO",
                "operator": "or"
            }
        }
    }

    res = es.search(index="hangang", body=body)
    return [h["_source"]["name"] for h in res["hits"]["hits"]]


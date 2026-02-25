# hangang/services/dashboard_service.py

from django.utils import timezone
from django.db import connection
from django.db.models import Count
import math

from hangang.models import (
    UserRecommendLog,
    ParkViewLog,
    SearchLog,
)

# 공원 검색 alias → 실제 place_name
PARK_ALIAS_MAP = {
    "뚝섬": "뚝섬한강공원",
    "강선": "강서한강공원",
    "강서": "강서한강공원",
    "망원": "망원한강공원",
    "양화": "양화한강공원",
    "여의": "여의도한강공원",
    "여의도": "여의도한강공원",
    "잠실": "잠실한강공원",
    "잠원": "잠원한강공원",
    "이촌": "이촌한강공원",
    "노들": "노들섬",
}

# ======================================================
# Utils
# ======================================================
def get_season(now=None):
    now = now or timezone.now()
    m = now.month
    if m in (12, 1, 2):
        return "winter"
    if m in (6, 7, 8):
        return "summer"
    if m in (3, 4, 5):
        return "spring"
    return "autumn"


SEASON_WEIGHTS = {
    "winter": {"congestion": 0.35, "temperature": 0.45, "population": 0.20},
    "summer": {"congestion": 0.40, "temperature": 0.30, "population": 0.30},
    "spring": {"congestion": 0.40, "temperature": 0.35, "population": 0.25},
    "autumn": {"congestion": 0.40, "temperature": 0.35, "population": 0.25},
}


def logistic_softcap(x, mid=75, k=0.12, out_min=40, out_max=88):
    s = 1 / (1 + math.exp(-k * (x - mid)))
    return out_min + (out_max - out_min) * s


# ======================================================
# 취향 분석
# ======================================================
def calculate_preference(user):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                COUNT(*) AS total_cnt,
                COUNT(*) FILTER (WHERE h.live_congestion_level = '여유') AS calm_cnt,
                COUNT(*) FILTER (
                    WHERE h.weather_time::time >= (h.sunset::time - interval '30 minutes')
                ) AS night_cnt,
                COUNT(*) FILTER (
                    WHERE h.temperature::float < 0 OR h.temperature::float > 30
                ) AS active_cnt
            FROM hangang_parkviewlog v
            JOIN hangang_park p ON v.park_id = p.id
            JOIN citydata_history h ON h.place_name = p.name
            WHERE v.user_id = %s
        """, [user.id])

        total, calm, night, active = cursor.fetchone()

    if total == 0:
        return {"calm": False, "night": False, "active": False}

    return {
        "calm": calm / total >= 0.5,
        "night": night / total >= 0.4,
        "active": active / total >= 0.3,
    }


# ======================================================
# 대시보드 요약 데이터
# ======================================================
def get_dashboard_summary(user):
    recent_views = (
        ParkViewLog.objects
        .filter(user=user)
        .select_related("park")
        .order_by("-created_at")[:3]
        .values("park__name", "created_at")
    )

    top_viewed_parks = (
        ParkViewLog.objects
        .filter(user=user)
        .values("park__name")
        .annotate(count=Count("id"))
        .order_by("-count")[:3]
    )

    raw_keywords = (
        SearchLog.objects
        .filter(user=user)
        .values("query")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    top_search_keywords = []
    for item in raw_keywords:
        query = item["query"]
        matched = PARK_ALIAS_MAP.get(query)

        top_search_keywords.append({
            "query": query,
            "count": item["count"],
            "park_name": matched,
        })

    recent_recommendations = (
        UserRecommendLog.objects
        .filter(user=user)
        .select_related("park")
        .order_by("-created_at")[:3]
        .values(
            "park__name",
            "score",
            "reason_json",
            "created_at"
        )
    )

    preference = calculate_preference(user)

    return {
        "recent_views": list(recent_views),
        "top_viewed_parks": list(top_viewed_parks),
        "top_search_keywords": top_search_keywords,
        "recent_recommendations": list(recent_recommendations),
        "preference": preference,
    }

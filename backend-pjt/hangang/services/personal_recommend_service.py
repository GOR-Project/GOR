from django.utils import timezone
from datetime import timedelta
from django.db import connection

from hangang.models import Park, UserRecommendLog
from .dashboard_service import (
    calculate_preference,
    get_season,
    SEASON_WEIGHTS,
    logistic_softcap,
)

MIN_VIEWS_FOR_RECO = 3


def get_personal_recommendations(user, should_log=False):
    # =========================
    # (1) 사용자 취향
    # =========================
    preference = calculate_preference(user)

    # =========================
    # (2) 최근 30일 조회 기반 affinity
    # =========================
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT p.name, COUNT(*) AS cnt
            FROM hangang_parkviewlog v
            JOIN hangang_park p ON v.park_id = p.id
            WHERE v.user_id = %s
              AND v.created_at >= NOW() - INTERVAL '30 days'
            GROUP BY p.name
        """, [user.id])
        rows = cursor.fetchall()

    view_cnt_map = {name: cnt for name, cnt in rows}
    total_views_30d = sum(view_cnt_map.values()) if view_cnt_map else 0
    max_view_cnt = max(view_cnt_map.values()) if view_cnt_map else 0

    # =========================
    # 신규 유저 게이트
    # =========================
    if total_views_30d < MIN_VIEWS_FOR_RECO:
        return {
            "eligible": False,
            "min_views": MIN_VIEWS_FOR_RECO,
            "current_views": total_views_30d,
            "message": "공원을 조금 더 둘러보면 맞춤 추천을 제공해드려요 🙂",
            "recommendations": []
        }

    # =========================
    # (3) 최신 환경 데이터
    # =========================
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                place_name,
                live_congestion_level,
                temperature,
                live_population_min,
                live_population_max
            FROM citydata_processed
        """)
        rows = cursor.fetchall()
        cols = [c[0] for c in cursor.description]
        citydata = [dict(zip(cols, r)) for r in rows]

    parks = {p.name: p for p in Park.objects.all()}

    # =========================
    # (4) 최근 추천 중복 방지
    # =========================
    recent_cutoff = timezone.now() - timedelta(days=3)

    recent_recommended_ids = set(
        UserRecommendLog.objects
        .filter(user=user, created_at__gte=recent_cutoff)
        .values_list("park_id", flat=True)
    )

    recommendations = []

    # =========================
    # (5) 추천 점수 계산
    # =========================
    for row in citydata:
        season = get_season()
        park = parks.get(row["place_name"])
        if not park:
            continue

        # ---------- 혼잡도 ----------
        congestion_score = {
            "여유": 100,
            "보통": 70,
            "약간 붐빔": 40,
            "붐빔": 10,
        }.get(row.get("live_congestion_level"), 50)

        # ---------- 기온 ----------
        try:
            temp = float(row.get("temperature"))
            comfort = {"winter": 8, "summer": 26, "spring": 20, "autumn": 20}[season]
            slope = {"winter": 6, "summer": 5, "spring": 4, "autumn": 4}[season]
            temp_score = max(0, 100 - abs(temp - comfort) * slope)
        except Exception:
            temp_score = 50

        # ---------- 인구 ----------
        try:
            avg_pop = (
                int(row.get("live_population_min")) +
                int(row.get("live_population_max"))
            ) / 2
            pop_score = max(0, 100 - min(avg_pop / 60, 100))
        except Exception:
            pop_score = 50

        # ---------- 환경 가중합 ----------
        w = SEASON_WEIGHTS[season]
        cong_part = congestion_score * w["congestion"]
        temp_part = temp_score * w["temperature"]
        pop_part = pop_score * w["population"]

        env_total = max(cong_part + temp_part + pop_part, 1)

        # ---------- 기여도 비율 ----------
        raw_parts = [cong_part, temp_part, pop_part]
        total = sum(raw_parts) if sum(raw_parts) > 0 else 1

        r0 = round(raw_parts[0] / total * 100)
        r1 = round(raw_parts[1] / total * 100)
        r2 = 100 - (r0 + r1)

        env_reasons = [
            {"factor": "혼잡도", "score": round(cong_part), "ratio": r0},
            {"factor": "기온", "score": round(temp_part), "ratio": r1},
            {"factor": "인구", "score": round(pop_part), "ratio": r2},
        ]

        # =========================
        # (6) 보너스 (최소화)
        # =========================
        bonus = 0
        pref_reasons = []

        if preference.get("calm") and row.get("live_congestion_level") == "여유":
            bonus += 6
            pref_reasons.append({
                "message": "조용한 공원을 선호하는 사용자 성향 반영"
            })

        view_cnt = view_cnt_map.get(park.name, 0)
        if max_view_cnt > 0 and view_cnt > 0:
            affinity = round((view_cnt / max_view_cnt) * 6)
            bonus += affinity
            pref_reasons.append({
                "message": "최근 자주 살펴본 공원"
            })

        if park.id in recent_recommended_ids:
            bonus -= 6
            pref_reasons.append({
                "message": "최근 추천 이력으로 점수 조정"
            })

        bonus = max(min(bonus, 10), -10)

        # =========================
        # (7) 최종 점수
        # =========================
        raw_score = env_total + bonus

        final_score = logistic_softcap(
            raw_score,
            mid=70,
            k=0.10,
            out_min=45,
            out_max=88
        )

        recommendations.append({
            "park_id": park.id,
            "name": park.name,
            "image": park.image_url,
            "score": round(final_score),
            "reasons": {
                "env": env_reasons,
                "preference": pref_reasons
            },
        })

    # =========================
    # 정렬 및 TOP3
    # =========================
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    top3 = recommendations[:3]

    # =========================
    # (8) 추천 로그 저장
    # =========================
    if should_log:
        for item in top3:
            exists = UserRecommendLog.objects.filter(
                user=user,
                park_id=item["park_id"],
                created_at__date=timezone.now().date()
            ).exists()

            if not exists:
                UserRecommendLog.objects.create(
                    user=user,
                    park_id=item["park_id"],
                    score=item["score"],
                    reason_json=item["reasons"]
                )

    return {
        "eligible": True,
        "min_views": MIN_VIEWS_FOR_RECO,
        "current_views": total_views_30d,
        "recommendations": top3
    }

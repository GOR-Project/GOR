# backend-pjt/hangang/views/dashboard.py

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from elasticsearch import Elasticsearch

from ..services.dashboard_service import get_dashboard_summary
from ..services.personal_recommend_service import get_personal_recommendations


# ======================================================
# 사용자 대시보드 요약
# ======================================================
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):
    """
    - 최근 본 공원
    - 자주 본 공원 TOP3
    - 자주 검색한 키워드
    - 이전 추천 기록
    - 사용자 취향 분석
    """
    return Response(
        get_dashboard_summary(request.user)
    )


# ======================================================
# 개인화 추천
# ======================================================
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def personal_recommendations(request):
    """
    query param:
    - log=true|false (추천 로그 저장 여부)
    """
    should_log = request.query_params.get("log", "true").lower() == "true"

    return Response(
        get_personal_recommendations(
            request.user,
            should_log=should_log
        )
    )


# ======================================================
# 추천 점수 히스토리
# ======================================================
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def recommendation_score_history(request, park_id):
    from ..models import UserRecommendLog

    logs = (
        UserRecommendLog.objects
        .filter(user=request.user, park_id=park_id)
        .order_by("-created_at")[:7]
        .values("score", "created_at")
    )

    history = list(reversed([
        {
            "score": l["score"],
            "time": l["created_at"].strftime("%m/%d %H:%M")
        }
        for l in logs
    ]))

    return Response({
        "park_id": park_id,
        "history": history
    })


# ======================================================
# 배치 리포트 (ES read-only)
# ======================================================
es = Elasticsearch("http://elasticsearch:9200")


@api_view(["GET"])
def batch_report(request):
    """
    Spark 배치 결과(평균 혼잡도 등)를 ES에서 조회
    """
    res = es.search(
        index="report_avg_population",
        size=20,
        sort="avg_population:desc"
    )
    return Response(
        [h["_source"] for h in res["hits"]["hits"]]
    )

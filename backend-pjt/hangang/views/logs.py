# backend-pjt/hangang/views/logs.py

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import SearchLog, Park, ParkViewLog, UserRecommendLog

from elasticsearch import Elasticsearch

# Elasticsearch 클라이언트 (한 번만 생성)
es = Elasticsearch("http://elasticsearch:9200")


# ==============================================================  
# search-log 저장 (JWT)  
#   - 프론트에서 body: { query: "잠실" }  
#   - hangang_parkviewlog 테이블에 raw 데이터 생성
#   - hangang_searchlog 테이블에 raw 데이터 생성
# ==============================================================  
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_search_log(request):
    keyword = request.data.get("query")
    if not keyword:
        return Response({"error": "query required"}, status=400)

    SearchLog.objects.create(
        user=request.user,
        query=keyword,
    )
    return Response({"message": "search log saved"})


# ==============================================================  
# recommend-log 저장 (JWT)  
#   - TOP3 카드 클릭 시 body: { park: "잠실한강공원", score: 87 }  
#   - hangang_park 테이블에 raw 데이터 생성
#   - hangang_parkviewlog 테이블에 raw 데이터 생성
#   - hangang_userrecommendlog 테이블에 raw 데이터 생성
# ==============================================================  
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_recommend_log(request):
    park_name = request.data.get("park")
    score = int(request.data.get("score", 0))

    if not park_name:
        return Response({"error": "park required"}, status=400)

    try:
        park, created = Park.objects.get_or_create(name=park_name)
    except Park.DoesNotExist:
        return Response({"error": "park not found"}, status=404)

    UserRecommendLog.objects.create(
        user=request.user,
        park=park,
        score=score,
    )
    return Response({"message": "recommend log saved"})


# ==============================================================  
# view-log 저장 (JWT)  
#   - search 결과 클릭, 상세 페이지 진입 시  
#   - body: { park: "잠실한강공원" }  
#   - hangang_park 테이블에 raw 데이터 생성
#   - hangang_parkviewlog 테이블에 raw 데이터 생성
# ==============================================================  
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_view_log(request):
    park_name = request.data.get("park")
    if not park_name:
        return Response({"error": "park required"}, status=400)

    try:
        park, created = Park.objects.get_or_create(name=park_name)
    except Park.DoesNotExist:
        return Response({"error": "park not found"}, status=404)

    ParkViewLog.objects.create(
        user=request.user,
        park=park,
    )
    return Response({"message": "view log saved"})

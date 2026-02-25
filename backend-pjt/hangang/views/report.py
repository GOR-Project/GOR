# backend-pjt/hangang/views/report.py

from rest_framework.decorators import api_view
from rest_framework.response import Response
from hangang.services.prediction_error_service import (
    get_prediction_error_stats
)

from elasticsearch import Elasticsearch

es = Elasticsearch("http://elasticsearch:9200")

@api_view(["GET"])
def recommend_top_report(request):
    """
    Spark 배치 리포트(추천 많이 받은 공원 TOP3)를 ES에서 읽어서 반환
    """
    index = "hangang-recommend"

    if not es.indices.exists(index=index):
        return Response({"results": []})

    res = es.search(
        index=index,
        size=10,
        query={"match_all": {}},
        sort=[{"recommend_count": {"order": "desc"}}],
    )

    results = [h["_source"] for h in res["hits"]["hits"]]
    return Response({"results": results})


@api_view(["GET"])
def prediction_error_stats(request):
    weekday = request.query_params.get("weekday")
    base_hour = request.query_params.get("base_hour")

    data = get_prediction_error_stats(
        weekday=weekday,
        base_hour=base_hour,
    )
    return Response(data)
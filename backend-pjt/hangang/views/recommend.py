# backend-pjt/hangang/views/recommend.py

from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..services.recommend_service import (
    get_today_recommendations,
    get_similar_parks,
    autocomplete,
    search,
)


@api_view(["GET"])
def recommend_today(request):
    return Response({
        "recommendations": get_today_recommendations()
    })


@api_view(["GET"])
def similar_parks(request, park_id):
    return JsonResponse({
        "similar": get_similar_parks(park_id)
    })


def autocomplete_parks(request):
    query = request.GET.get("q", "").strip()
    if not query:
        return JsonResponse({"results": []})

    return JsonResponse({
        "results": [{"name": n} for n in autocomplete(query)]
    })


def search_parks(request):
    query = request.GET.get("q", "").strip()
    if not query:
        return JsonResponse({"results": [], "suggestion": None})

    return JsonResponse({
        "results": [{"name": n} for n in search(query)],
        "suggestion": None
    })

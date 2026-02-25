# backend-pjt/hangang/views/park.py

from django.http import JsonResponse
import difflib
from math import radians, sin, cos, sqrt, atan2

from datetime import timedelta
from django.utils.timezone import now

from data.coords import parks, stations

from ..models import AirQualityHistory
from hangang.services.air_quality_service import fetch_air_quality, save_air_quality 
from hangang.data.park_district_map import PARK_DISTRICT_MAP


# ==============================================================  
# Haversine 거리 계산  
# ==============================================================  
def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))


# ==============================================================  
# nearest_park  
# ==============================================================  
def nearest_park(request):
    user_input = request.GET.get("station", "")
    if not user_input:
        return JsonResponse({"error": "station required"}, status=400)

    match = difflib.get_close_matches(user_input, stations.keys(), n=1, cutoff=0.4)
    if not match:
        return JsonResponse({"error": "no matching station"}, status=404)

    st = match[0]
    st_lat, st_lon = stations[st]

    distances = []
    for park, (p_lat, p_lon) in parks.items():
        dist = haversine(st_lat, st_lon, p_lat, p_lon)
        distances.append({
            "park": park,
            "distance_km": round(dist, 2),
        })

    distances.sort(key=lambda x: x["distance_km"])

    return JsonResponse({
        "input": user_input,
        "matched_station": st,
        "nearest": distances[0],
        "top3": distances[:3],
    })


# ==============================================================  
# park_air_quality  
# ==============================================================  
def park_air_quality(request, name):
    district_code = PARK_DISTRICT_MAP.get(name)  # 변수명 명확히(코드임)

    if not district_code:
        return JsonResponse({"error": "district mapping not found"}, status=404)

    try:
        data = fetch_air_quality(district_code)
    except Exception as e:
        return JsonResponse({"error": "air quality api failed", "detail": str(e)}, status=502)

    if not data:
        # ✅ 200으로 내려서 프론트에서 "집계 중" 처리 가능
        return JsonResponse({
            "data": None,
            "message": "No air quality data available for this park.",
        })

    # ✅ 데이터가 있으면 히스토리 저장
    try:
        save_air_quality(name, data)
    except Exception as e:
        # 저장 실패해도 실시간 표시 자체는 가능해야 하므로 저장 에러는 무시/로그 처리 권장
        # print("save_air_quality failed:", e)
        pass

    return JsonResponse({"data": data})


# ==============================================================  
# air_quality_history (최근 6시간)
# ==============================================================  
def air_quality_history(request, park_name):
    since = now() - timedelta(hours=6)

    qs = (
        AirQualityHistory.objects
        .filter(park_name=park_name, measured_at__gte=since)
        .order_by("measured_at")
    )

    return JsonResponse({
        "data": [
            {
                "time": q.measured_at.strftime("%H:%M"),
                "cai": q.cai,
                "pm10": q.pm10,
                "pm25": q.pm25,
                "ozone": q.ozone,
            }
            for q in qs
        ]
    })

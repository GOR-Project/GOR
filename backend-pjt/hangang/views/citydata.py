# backend-pjt/hangang/views/citydata.py

from django.http import JsonResponse
from django.db import connection
from hangang.services.park_score_service import calculate_park_score

# ==============================================================  
# 실시간 citydata 전체조회  
# ==============================================================  
def get_citydata(request):
    with connection.cursor() as cur:
        cur.execute("""
            SELECT *
            FROM citydata_processed
            ORDER BY place_name ASC;
        """)

        rows = cur.fetchall()
        columns = [c[0] for c in cur.description]

    data = []

    for r in rows:
        item = dict(zip(columns, r))

        score_data = calculate_park_score(item)
        item["score"] = score_data["score"]
        item["score_breakdown"] = score_data["breakdown"]

        data.append(item)

    return JsonResponse({"status": "success", "data": data})


# ==============================================================  
# 단일 공원 상세 조회  
#   - 여기서는 조회만 하고,  
#   - 실제 "내가 이 공원을 본 기록"은 /api/view_log/ 에서 저장  
# ==============================================================  
def get_single_park(request, name):
    with connection.cursor() as cur:
        cur.execute("""
            SELECT *
            FROM citydata_processed
            WHERE place_name = %s
            LIMIT 1;
        """, [name])

        row = cur.fetchone()

    if not row:
        return JsonResponse({"status": "error", "message": "Park not found"}, status=404)

    columns = [c[0] for c in cur.description]
    data = dict(zip(columns, row))
    
    score_data = calculate_park_score(data)
    data["score"] = score_data["score"]
    data["score_breakdown"] = score_data["breakdown"]

    return JsonResponse({"status": "success", "data": data})
# backend-pjt/hangang/views/views_chatbot.py

import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from hangang.services.chat_log_service import log_chatbot_click


@csrf_exempt
def chatbot_click(request):
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body.decode("utf-8"))
    except Exception:
        body = {}

    park_name = body.get("park_name") or body.get("park") or ""
    source_query = body.get("source_query") or body.get("query")

    if not park_name:
        return JsonResponse({"status": "error", "message": "park_name required"}, status=400)

    log_chatbot_click(getattr(request, "user", None), park_name, source_query)
    return JsonResponse({"status": "success"})

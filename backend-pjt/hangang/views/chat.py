# backend-pjt/hangang/views/chat.py

import json
from django.http import StreamingHttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import csrf_exempt

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from ..services.chat_service import run_chat, stream_chat


def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@csrf_exempt
@require_GET
def chat_stream(request):
    query = (request.GET.get("q") or "").strip()
    if not query:
        return HttpResponseBadRequest("q required")

    user = request.user if request.user.is_authenticated else None

    def event_stream():
        for msg in stream_chat(query, user):
            yield f"data: {msg}\n\n"

    resp = StreamingHttpResponse(
        event_stream(),
        content_type="text/event-stream; charset=utf-8"
    )
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"
    return resp


@api_view(["POST"])
@permission_classes([AllowAny])
def chat(request):
    message = request.data.get("message", "").strip()
    if not message:
        return Response({"error": "message required"}, status=400)

    user = request.user if request.user.is_authenticated else None
    return Response(
        run_chat(message, user)
    )

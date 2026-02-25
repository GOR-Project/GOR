# backend-pjt/hangang/views/auth.py

from django.http import JsonResponse
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
import json

from rest_framework_simplejwt.tokens import RefreshToken


# ==============================================================  
# SIGNUP  
# ==============================================================  
@csrf_exempt
def signup(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    data = json.loads(request.body)
    email = data.get("email")
    password = data.get("password")
    name = data.get("name", "")

    if User.objects.filter(username=email).exists():
        return JsonResponse({"error": "Email already registered"}, status=400)

    User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=name,
    )

    return JsonResponse({"message": "Signup complete!"}, status=201)


# ==============================================================  
# LOGIN — JWT 발급  
# ==============================================================  
@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    data = json.loads(request.body)
    email = data.get("username")
    password = data.get("password")

    try:
        user = User.objects.get(username=email)
    except User.DoesNotExist:
        return JsonResponse({"error": "Invalid credentials"}, status=400)

    if not user.check_password(password):
        return JsonResponse({"error": "Invalid credentials"}, status=400)

    refresh = RefreshToken.for_user(user)

    return JsonResponse({
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "name": user.first_name,
        "email": user.username,
    })


@csrf_exempt
def check_email(request):
    """
    GET /api/auth/check-email/?email=xxx@example.com
    응답: { "available": true/false }
    """
    if request.method != "GET":
        return JsonResponse({"error": "Only GET allowed"}, status=405)

    email = request.GET.get("email", "").strip()
    if not email:
        return JsonResponse({"available": False, "reason": "email_required"}, status=400)

    exists = User.objects.filter(username=email).exists()
    return JsonResponse({"available": (not exists)})
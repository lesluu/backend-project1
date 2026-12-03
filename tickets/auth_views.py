from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile
from .serializers import RegisterSerializer, UserOutSerializer


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username")
        if not username:
            return Response(
                {"error": "Username is required", "field": "username"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if User.objects.filter(username=username).exists():
            return Response(
                {"error": "Username already taken", "field": "username"},
                status=status.HTTP_409_CONFLICT,
            )
        s = RegisterSerializer(data=request.data)
        if s.is_valid():
            user = s.save()
            UserProfile.objects.create(user=user, role="user")
            return Response(
                {"id": user.id, "username": user.username},
                status=status.HTTP_201_CREATED,
            )
        field, messages = next(iter(s.errors.items()))
        return Response(
            {"error": str(messages[0]), "field": field},
            status=status.HTTP_400_BAD_REQUEST,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")

        ip = request.META.get("REMOTE_ADDR") or "unknown"

        user_key = f"login_attempts:user:{username}"
        ip_key = f"login_attempts:ip:{ip}"

        user_attempts = cache.get(user_key, 0)
        ip_attempts = cache.get(ip_key, 0)

        if user_attempts >= 5 or ip_attempts >= 5:
            return Response(
                {"error": "Too many attempts"},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(username=username, password=password)

        if not user:
            cache.set(user_key, user_attempts + 1, timeout=60)
            cache.set(ip_key, ip_attempts + 1, timeout=60)
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        cache.delete(user_key)
        cache.delete(ip_key)
        refresh = RefreshToken.for_user(user)
        return Response({"access_token": str(refresh.access_token)})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserOutSerializer(request.user).data)
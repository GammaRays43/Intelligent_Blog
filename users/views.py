from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from rest_framework import generics, permissions, response, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.views import APIView

from users.authentication import build_access_token, build_refresh_token, decode_token
from users.serializers import (
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    TokenRefreshSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *_, **__):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return response.Response(
            {
                "message": "注册成功。",
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": build_access_token(user),
                    "refresh": build_refresh_token(user),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        return response.Response(
            {
                "message": "登录成功。",
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": build_access_token(user),
                    "refresh": build_refresh_token(user),
                },
            }
        )


class TokenRefreshView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = decode_token(serializer.validated_data["refresh"], expected_type="refresh")
        try:
            user = User.objects.get(id=payload["sub"], is_active=True)
        except ObjectDoesNotExist as exc:
            raise AuthenticationFailed("用户不存在或已禁用。") from exc
        return response.Response(
            {
                "access": build_access_token(user),
                "refresh": build_refresh_token(user),
            }
        )


class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return response.Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return response.Response(
            {
                "message": "资料更新成功。",
                "user": UserSerializer(request.user).data,
            }
        )

# Create your views here.

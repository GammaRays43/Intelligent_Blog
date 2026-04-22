from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

User = get_user_model()


def _build_token(user, token_type, lifetime_seconds):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=lifetime_seconds)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def build_access_token(user):
    return _build_token(user, "access", settings.JWT_ACCESS_TOKEN_LIFETIME)


def build_refresh_token(user):
    return _build_token(user, "refresh", settings.JWT_REFRESH_TOKEN_LIFETIME)


def decode_token(token, expected_type="access"):
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise exceptions.AuthenticationFailed("Token 已过期。") from exc
    except jwt.InvalidTokenError as exc:
        raise exceptions.AuthenticationFailed("无效的 Token。") from exc

    if payload.get("type") != expected_type:
        raise exceptions.AuthenticationFailed("Token 类型不正确。")
    return payload


class JWTAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).decode("utf-8")
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None

        payload = decode_token(parts[1], expected_type="access")

        try:
            user = User.objects.get(id=payload["sub"], is_active=True)
        except User.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed("用户不存在或已禁用。") from exc

        return (user, parts[1])

from rest_framework import permissions
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_services.serializers import (
    CommentModerationRequestSerializer,
    QARequestSerializer,
    SummarySerializer,
    TranslationSerializer,
)
from ai_services.services import (
    answer_question,
    get_rag_status,
    moderate_comment_content,
    summarize_article,
    sync_articles_to_rag_store,
    translate_text,
)
from users.models import User


class AuthorOrAdminPermissionMixin:
    def ensure_manage_permission(self, request):
        if request.user.role not in {User.Role.ADMIN, User.Role.AUTHOR}:
            return Response({"detail": "没有执行该操作的权限。"}, status=status.HTTP_403_FORBIDDEN)
        return None


class SummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = SummarySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        summary = summarize_article(serializer.validated_data["content"])
        return Response({"summary": summary})


class TranslationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = TranslationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = translate_text(**serializer.validated_data)
        return Response(result)


class QAView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = QARequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = answer_question(**serializer.validated_data)
        return Response(result)


class CommentModerationView(AuthorOrAdminPermissionMixin, APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        denied = self.ensure_manage_permission(request)
        if denied:
            return denied
        serializer = CommentModerationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = moderate_comment_content(serializer.validated_data["content"])
        return Response(result)


class RAGSyncView(AuthorOrAdminPermissionMixin, APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        denied = self.ensure_manage_permission(request)
        if denied:
            return denied
        return Response(sync_articles_to_rag_store())


class RAGStatusView(AuthorOrAdminPermissionMixin, APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        denied = self.ensure_manage_permission(request)
        if denied:
            return denied
        return Response(get_rag_status())

# Create your views here.

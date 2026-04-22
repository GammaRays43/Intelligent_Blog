from django.urls import path

from ai_services.views import (
    CommentModerationView,
    QAView,
    RAGStatusView,
    RAGSyncView,
    SummaryView,
    TranslationView,
)

urlpatterns = [
    path("summarize/", SummaryView.as_view(), name="ai-summarize"),
    path("translate/", TranslationView.as_view(), name="ai-translate"),
    path("qa/", QAView.as_view(), name="ai-qa"),
    path("moderate-comment/", CommentModerationView.as_view(), name="ai-moderate-comment"),
    path("rag/status/", RAGStatusView.as_view(), name="ai-rag-status"),
    path("rag/sync/", RAGSyncView.as_view(), name="ai-rag-sync"),
]

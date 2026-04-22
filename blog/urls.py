from django.urls import include, path
from rest_framework.routers import DefaultRouter

from blog.views import (
    ArticleViewSet,
    CategoryViewSet,
    CommentViewSet,
    DashboardStatsView,
    TagViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("tags", TagViewSet, basename="tag")
router.register("articles", ArticleViewSet, basename="article")
router.register("comments", CommentViewSet, basename="comment")

urlpatterns = [
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("", include(router.urls)),
]

from django.db.models import BooleanField, Count, Exists, OuterRef, Q, Value
from django.db.models.functions import TruncDate
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_services.services import moderate_comment_content
from blog.models import Article, ArticleFavorite, ArticleLike, Category, Comment, Tag
from blog.permissions import (
    IsAdminOrReadOnly,
    IsAuthorAdminOrReadOnly,
    IsCommentOwnerOrModerator,
)
from blog.serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    ArticleWriteSerializer,
    CategorySerializer,
    CommentCreateSerializer,
    CommentModerationSerializer,
    CommentSerializer,
    TagSerializer,
)
from users.models import User


def _annotate_article_metrics(queryset, user):
    annotations = {
        "comments_count": Count("comments", distinct=True),
        "likes_count": Count("likes", distinct=True),
        "favorites_count": Count("favorites", distinct=True),
    }
    if user.is_authenticated:
        annotations["is_liked"] = Exists(
            ArticleLike.objects.filter(article=OuterRef("pk"), user=user)
        )
        annotations["is_favorited"] = Exists(
            ArticleFavorite.objects.filter(article=OuterRef("pk"), user=user)
        )
    else:
        annotations["is_liked"] = Value(False, output_field=BooleanField())
        annotations["is_favorited"] = Value(False, output_field=BooleanField())
    return queryset.annotate(**annotations)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"


class ArticleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthorAdminOrReadOnly]
    lookup_field = "slug"

    def get_queryset(self):
        queryset = _annotate_article_metrics(
            Article.objects.select_related("author", "category").prefetch_related("tags"),
            self.request.user,
        )

        user = self.request.user
        if not user.is_authenticated or user.role == User.Role.READER:
            queryset = queryset.filter(status=Article.Status.PUBLISHED)

        params = self.request.query_params
        keyword = params.get("q")
        category = params.get("category")
        tag = params.get("tag")
        status_value = params.get("status")
        featured = params.get("featured")

        if keyword:
            queryset = queryset.filter(
                Q(title__icontains=keyword)
                | Q(excerpt__icontains=keyword)
                | Q(content__icontains=keyword)
            )
        if category:
            queryset = queryset.filter(category__slug=category)
        if tag:
            queryset = queryset.filter(tags__slug=tag)
        if status_value and user.is_authenticated and user.role in {User.Role.ADMIN, User.Role.AUTHOR}:
            queryset = queryset.filter(status=status_value)
        if featured in {"true", "false"}:
            queryset = queryset.filter(is_featured=(featured == "true"))

        return queryset.distinct().order_by("-is_featured", "-published_at", "-created_at")

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return ArticleWriteSerializer
        if self.action == "retrieve":
            return ArticleDetailSerializer
        return ArticleListSerializer

    def retrieve(self, request, *args, **kwargs):
        del request, args, kwargs
        instance = self.get_object()
        instance.view_count += 1
        instance.save(update_fields=["view_count", "updated_at"])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=["post", "delete"], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, *args, **kwargs):
        del args, kwargs
        article = self.get_object()
        if request.method == "POST":
            _, created = ArticleLike.objects.get_or_create(article=article, user=request.user)
            return Response(
                {
                    "liked": True,
                    "created": created,
                    "likes_count": article.likes.count(),
                },
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
            )

        ArticleLike.objects.filter(article=article, user=request.user).delete()
        return Response(
            {
                "liked": False,
                "likes_count": article.likes.count(),
            }
        )

    @action(detail=True, methods=["post", "delete"], permission_classes=[permissions.IsAuthenticated])
    def favorite(self, request, *args, **kwargs):
        del args, kwargs
        article = self.get_object()
        if request.method == "POST":
            _, created = ArticleFavorite.objects.get_or_create(article=article, user=request.user)
            return Response(
                {
                    "favorited": True,
                    "created": created,
                    "favorites_count": article.favorites.count(),
                },
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
            )

        ArticleFavorite.objects.filter(article=article, user=request.user).delete()
        return Response(
            {
                "favorited": False,
                "favorites_count": article.favorites.count(),
            }
        )

    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def favorites(self, request):
        queryset = self.get_queryset().filter(favorites__user=request.user)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def liked(self, request):
        queryset = self.get_queryset().filter(likes__user=request.user)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.IsAuthenticatedOrReadOnly])
    def comments(self, request, *args, **kwargs):
        del args, kwargs
        article = self.get_object()
        if request.method == "GET":
            queryset = article.comments.select_related("user")
            if not request.user.is_authenticated or request.user.role == User.Role.READER:
                queryset = queryset.filter(status=Comment.Status.APPROVED)
            serializer = CommentSerializer(queryset, many=True)
            return Response(serializer.data)

        serializer = CommentCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(article=article)
        moderation = moderate_comment_content(comment.content)
        comment.status = moderation["status"]
        comment.moderation_reason = moderation["reason"]
        comment.save(update_fields=["status", "moderation_reason", "updated_at"])
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class CommentViewSet(
    mixins.DestroyModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Comment.objects.select_related("article", "user")
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated, IsCommentOwnerOrModerator]

    def get_queryset(self):
        queryset = super().get_queryset()
        article_slug = self.request.query_params.get("article")
        status_value = self.request.query_params.get("status")

        if self.request.user.role == User.Role.READER:
            queryset = queryset.filter(user=self.request.user)

        if article_slug:
            queryset = queryset.filter(article__slug=article_slug)
        if status_value:
            queryset = queryset.filter(status=status_value)

        return queryset

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def moderate(self, request, *args, **kwargs):
        del args, kwargs
        comment = self.get_object()
        if request.user.role not in {User.Role.ADMIN, User.Role.AUTHOR}:
            return Response({"detail": "没有审核权限。"}, status=status.HTTP_403_FORBIDDEN)
        serializer = CommentModerationSerializer(comment, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CommentSerializer(comment).data)


class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role not in {User.Role.ADMIN, User.Role.AUTHOR}:
            return Response({"detail": "没有查看后台统计的权限。"}, status=status.HTTP_403_FORBIDDEN)

        articles = Article.objects.all()
        published_articles = articles.filter(status=Article.Status.PUBLISHED)
        comments = Comment.objects.all()

        overview = {
            "users_total": User.objects.count(),
            "authors_total": User.objects.filter(role=User.Role.AUTHOR).count(),
            "articles_total": articles.count(),
            "published_articles_total": published_articles.count(),
            "comments_total": comments.count(),
            "approved_comments_total": comments.filter(status=Comment.Status.APPROVED).count(),
            "likes_total": ArticleLike.objects.count(),
            "favorites_total": ArticleFavorite.objects.count(),
            "categories_total": Category.objects.count(),
            "tags_total": Tag.objects.count(),
        }

        article_trend = list(
            published_articles.annotate(day=TruncDate("published_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")[:14]
        )
        comment_trend = list(
            comments.annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")[:14]
        )
        category_distribution = list(
            Category.objects.annotate(
                article_count=Count(
                    "articles",
                    filter=Q(articles__status=Article.Status.PUBLISHED),
                    distinct=True,
                )
            )
            .values("id", "name", "slug", "article_count")
            .order_by("-article_count", "name")
        )
        hot_articles = list(
            _annotate_article_metrics(
                published_articles.select_related("author", "category").prefetch_related("tags"),
                request.user,
            )
            .order_by("-view_count", "-likes_count", "-favorites_count", "-comments_count")[:5]
            .values(
                "id",
                "title",
                "slug",
                "view_count",
                "likes_count",
                "favorites_count",
                "comments_count",
            )
        )

        return Response(
            {
                "overview": overview,
                "article_trend": article_trend,
                "comment_trend": comment_trend,
                "category_distribution": category_distribution,
                "hot_articles": hot_articles,
            }
        )

# Create your views here.

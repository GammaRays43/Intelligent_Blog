from rest_framework import serializers

from blog.models import Article, Category, Comment, Tag
from users.serializers import UserSerializer


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class ArticleListSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(read_only=True, many=True)
    comments_count = serializers.IntegerField(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    favorites_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.BooleanField(read_only=True)
    is_favorited = serializers.BooleanField(read_only=True)

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "slug",
            "author",
            "category",
            "tags",
            "excerpt",
            "cover_image",
            "status",
            "is_featured",
            "view_count",
            "likes_count",
            "favorites_count",
            "is_liked",
            "is_favorited",
            "published_at",
            "created_at",
            "updated_at",
            "comments_count",
        ]


class ArticleDetailSerializer(ArticleListSerializer):
    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ["content"]


class ArticleWriteSerializer(serializers.ModelSerializer):
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        source="tags",
        many=True,
        required=False,
    )

    class Meta:
        model = Article
        fields = [
            "id",
            "slug",
            "title",
            "category",
            "tag_ids",
            "excerpt",
            "content",
            "cover_image",
            "status",
            "is_featured",
        ]
        read_only_fields = ["id", "slug"]

    def create(self, validated_data):
        tags = validated_data.pop("tags", [])
        article = Article.objects.create(author=self.context["request"].user, **validated_data)
        article.tags.set(tags)
        return article

    def update(self, instance, validated_data):
        tags = validated_data.pop("tags", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tags is not None:
            instance.tags.set(tags)
        return instance


class CommentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "article",
            "user",
            "content",
            "status",
            "moderation_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "status",
            "moderation_reason",
            "created_at",
            "updated_at",
        ]


class CommentModerationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["status", "moderation_reason"]


class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["id", "content"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        return Comment.objects.create(user=self.context["request"].user, **validated_data)

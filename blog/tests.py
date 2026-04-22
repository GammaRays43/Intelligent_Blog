from rest_framework import status
from rest_framework.test import APITestCase

from blog.models import Article, ArticleFavorite, ArticleLike, Category, Comment, Tag
from users.authentication import build_access_token
from users.models import User


class BlogAPITestCase(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username="author",
            password="12345678",
            role=User.Role.AUTHOR,
        )
        self.admin = User.objects.create_user(
            username="admin",
            password="12345678",
            role=User.Role.ADMIN,
        )
        self.reader = User.objects.create_user(
            username="reader",
            password="12345678",
            role=User.Role.READER,
        )
        self.category = Category.objects.create(name="Django")
        self.tag = Tag.objects.create(name="LLM")
        self.article = Article.objects.create(
            title="Django 与 LLM",
            author=self.author,
            category=self.category,
            excerpt="测试摘要",
            content="# 内容\n\n这是一篇测试文章，用于验证问答与评论接口。",
            status=Article.Status.PUBLISHED,
        )
        self.article.tags.add(self.tag)

    def authenticate(self, user):
        token = build_access_token(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_article_list_and_comment_flow(self):
        list_response = self.client.get("/api/articles/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data["count"], 1)

        self.authenticate(self.reader)
        comment_response = self.client.post(
            f"/api/articles/{self.article.slug}/comments/",
            {"content": "文章写得很清楚。"},
            format="json",
        )
        self.assertEqual(comment_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Comment.objects.count(), 1)
        self.assertEqual(Comment.objects.first().status, Comment.Status.APPROVED)

    def test_ai_qa_endpoint(self):
        self.authenticate(self.reader)
        qa_response = self.client.post(
            "/api/ai/qa/",
            {"question": "Django 如何结合 LLM？", "article_id": self.article.id},
            format="json",
        )
        self.assertEqual(qa_response.status_code, status.HTTP_200_OK)
        self.assertIn("answer", qa_response.data)
        self.assertEqual(len(qa_response.data["references"]), 1)

    def test_like_and_favorite_flow(self):
        self.authenticate(self.reader)
        like_response = self.client.post(f"/api/articles/{self.article.slug}/like/")
        self.assertEqual(like_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ArticleLike.objects.filter(article=self.article, user=self.reader).exists())

        favorite_response = self.client.post(f"/api/articles/{self.article.slug}/favorite/")
        self.assertEqual(favorite_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ArticleFavorite.objects.filter(article=self.article, user=self.reader).exists())

        detail_response = self.client.get(f"/api/articles/{self.article.slug}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertTrue(detail_response.data["is_liked"])
        self.assertTrue(detail_response.data["is_favorited"])

    def test_dashboard_stats_endpoint(self):
        ArticleLike.objects.create(article=self.article, user=self.reader)
        ArticleFavorite.objects.create(article=self.article, user=self.reader)
        self.authenticate(self.admin)
        response = self.client.get("/api/dashboard/stats/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["overview"]["likes_total"], 1)
        self.assertEqual(response.data["overview"]["favorites_total"], 1)

    def test_create_article_returns_slug(self):
        self.authenticate(self.author)
        response = self.client.post(
            "/api/articles/",
            {
                "title": "新建文章返回 slug",
                "category": self.category.id,
                "tag_ids": [self.tag.id],
                "excerpt": "返回 slug 的测试",
                "content": "# 标题\n\n测试内容",
                "status": "published",
                "is_featured": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["slug"])

# Create your tests here.

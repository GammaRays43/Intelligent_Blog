from rest_framework import status
from rest_framework.test import APITestCase

from blog.models import Article, Category
from users.authentication import build_access_token
from users.models import User


class AIDocsAndRAGTestCase(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            username="author2",
            password="12345678",
            role=User.Role.AUTHOR,
        )
        category = Category.objects.create(name="Python")
        Article.objects.create(
            title="RAG 测试文章",
            author=self.author,
            category=category,
            excerpt="用于同步语料",
            content="LangChain 与 FAISS 可以用于构建 RAG 检索系统。",
            status=Article.Status.PUBLISHED,
        )

    def authenticate(self):
        token = build_access_token(self.author)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_openapi_and_swagger_pages(self):
        schema_response = self.client.get("/api/schema/")
        self.assertEqual(schema_response.status_code, status.HTTP_200_OK)

        docs_response = self.client.get("/api/docs/")
        self.assertEqual(docs_response.status_code, status.HTTP_200_OK)
        self.assertIn("SwaggerUIBundle", docs_response.content.decode("utf-8"))

    def test_rag_sync_and_status(self):
        self.authenticate()
        sync_response = self.client.post("/api/ai/rag/sync/", format="json")
        self.assertEqual(sync_response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(sync_response.data["documents_count"], 1)
        self.assertGreaterEqual(sync_response.data["chunks_count"], 1)
        self.assertTrue(sync_response.data["faiss_available"])
        self.assertEqual(sync_response.data["retriever"], "langchain_faiss_hash")

        status_response = self.client.get("/api/ai/rag/status/")
        self.assertEqual(status_response.status_code, status.HTTP_200_OK)
        self.assertTrue(status_response.data["corpus_exists"])
        self.assertTrue(status_response.data["chunks_exists"])
        self.assertTrue(status_response.data["faiss_available"])
        self.assertEqual(status_response.data["retriever"], "langchain_faiss_hash")
        self.assertEqual(status_response.data["llm_provider"], "deepseek")
        self.assertEqual(status_response.data["llm_model"], "deepseek-chat")

    def test_qa_uses_rag_chunks(self):
        self.authenticate()
        self.client.post("/api/ai/rag/sync/", format="json")
        qa_response = self.client.post(
            "/api/ai/qa/",
            {"question": "LangChain 和 FAISS 在这里用来做什么？", "top_k": 3},
            format="json",
        )
        self.assertEqual(qa_response.status_code, status.HTTP_200_OK)
        self.assertIn("answer", qa_response.data)
        self.assertIn("retrieval_mode", qa_response.data)
        self.assertGreaterEqual(len(qa_response.data["chunks"]), 1)
        self.assertEqual(qa_response.data["retrieval_mode"], "langchain_faiss_hash")

import json

from django.core.management.base import BaseCommand

from ai_services.services import get_rag_status, sync_articles_to_rag_store


class Command(BaseCommand):
    help = "重建智能博客平台的 RAG 语料、分块与向量索引。"

    def handle(self, *args, **options):
        del args, options
        result = sync_articles_to_rag_store()
        status = get_rag_status()
        payload = {
            "sync_result": result,
            "rag_status": status,
        }
        self.stdout.write(self.style.SUCCESS(json.dumps(payload, ensure_ascii=False, indent=2)))

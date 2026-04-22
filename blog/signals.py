from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from ai_services.services import sync_articles_to_rag_store
from blog.models import Article


@receiver(post_save, sender=Article)
def sync_rag_on_article_save(sender, instance, **kwargs):
    del sender, kwargs
    if instance.status == Article.Status.PUBLISHED:
        sync_articles_to_rag_store()


@receiver(post_delete, sender=Article)
def sync_rag_on_article_delete(sender, instance, **kwargs):
    del sender, instance, kwargs
    sync_articles_to_rag_store()

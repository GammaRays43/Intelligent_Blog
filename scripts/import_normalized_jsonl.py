import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import django

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.text import slugify

from blog.models import Article, Category, Tag
from users.models import User


def normalize_excerpt(text, fallback):
    text = (text or fallback or "").strip()
    text = " ".join(text.split())
    return text[:180]


def get_or_create_safe_tag(name):
    name = str(name).strip()[:50]
    existing = Tag.objects.filter(name=name).first()
    if existing:
        return existing

    base_slug = slugify(name)
    if not base_slug:
        base_slug = f"tag-{hashlib.md5(name.encode('utf-8')).hexdigest()[:12]}"

    candidate = base_slug
    index = 1
    while Tag.objects.filter(slug=candidate).exists():
        candidate = f"{base_slug}-{index}"
        index += 1

    return Tag.objects.create(name=name, slug=candidate)


def build_content(item):
    title = item.get("title", "").strip()
    content_clean = (item.get("content_clean") or "").strip()
    source = item.get("source") or "未知来源"
    source_type = item.get("source_type") or "unknown"
    url = item.get("url") or ""
    author = item.get("author") or "未知作者"
    published_at = item.get("published_at") or ""
    language = item.get("language") or "unknown"
    relevance = item.get("ai_relevance_score")
    keywords = item.get("ai_relevance_keywords") or []

    summary = content_clean or title or "该条目暂无摘要。"
    keyword_line = "、".join(str(keyword) for keyword in keywords if keyword) or "无"

    return f"""# {title}

## 内容摘要

{summary}

## 元信息

- 来源：{source}
- 来源类型：{source_type}
- 作者：{author}
- 发布时间：{published_at or '未知'}
- 语言：{language}
- AI相关度：{relevance if relevance is not None else '未知'}
- 关键词：{keyword_line}

## 原文链接

- {url or '无'}

## 整理说明

本文由外部资讯数据文件导入，用于博客展示、检索和 RAG 知识库构建。当前保留标题、摘要和来源链接，不做全文转载。
""".strip()


def import_jsonl(file_path):
    admin = User.objects.filter(role="admin").first() or User.objects.filter(role="author").first()
    if not admin:
        raise RuntimeError("No admin/author user found")

    category, _ = Category.objects.get_or_create(
        name="外部AI资讯",
        defaults={"description": "通过标准化 JSONL 数据导入的 AI 资讯聚合内容"},
    )
    base_tags = []
    for tag_name in ["外部资讯", "AI资讯导入"]:
        base_tags.append(get_or_create_safe_tag(tag_name))

    created = 0
    updated = 0
    imported_titles = []

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)

            title = (item.get("title") or "").strip()
            if not title:
                continue

            excerpt = normalize_excerpt(item.get("content_clean"), title)
            content = build_content(item)
            published_at = parse_datetime(item.get("published_at") or "") or timezone.now()

            article, is_created = Article.objects.get_or_create(
                title=title,
                defaults={
                    "author": admin,
                    "category": category,
                    "excerpt": excerpt,
                    "content": content,
                    "status": Article.Status.PUBLISHED,
                    "is_featured": False,
                    "published_at": published_at,
                },
            )

            if not is_created:
                article.author = admin
                article.category = category
                article.excerpt = excerpt
                article.content = content
                article.status = Article.Status.PUBLISHED
                article.published_at = published_at
                article.save()
                updated += 1
            else:
                created += 1

            tag_objects = list(base_tags)
            source_name = item.get("source")
            if source_name:
                tag_objects.append(get_or_create_safe_tag(source_name))

            for tag_name in (item.get("tags") or [])[:5]:
                if tag_name:
                    tag_objects.append(get_or_create_safe_tag(tag_name))

            article.tags.set(tag_objects)
            imported_titles.append(article.title)

    return {
        "created": created,
        "updated": updated,
        "total_processed": len(imported_titles),
        "category": category.name,
        "author": admin.username,
    }


def main():
    parser = argparse.ArgumentParser(description="Import normalized JSONL news data into blog articles.")
    parser.add_argument("file", help="Path to normalized JSONL file")
    args = parser.parse_args()

    result = import_jsonl(args.file)
    print(result)


if __name__ == "__main__":
    main()

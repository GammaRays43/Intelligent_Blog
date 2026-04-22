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

from blog.models import Article, Category, Tag
from users.models import User

ARTICLES = [
    {
        "title": "国产多模态Agent拿下医学分割SOTA！不用改模型、不加token",
        "link": "https://www.qbitai.com/2026/04/404604.html",
        "excerpt": "已被CVPR 2026接收",
    },
    {
        "title": "这些人读个博一年能挣几十万？2026苹果学者名单公布了",
        "link": "https://www.qbitai.com/2026/04/404481.html",
        "excerpt": "苹果版“顶尖AI人才计划”",
    },
    {
        "title": "大厂AI抢人大战，从实习生开始",
        "link": "https://www.qbitai.com/2026/04/404470.html",
        "excerpt": "量子位公开资讯整理导入",
    },
    {
        "title": "全球首个世界统一模型发布，机器人家庭成员来了！",
        "link": "https://www.qbitai.com/2026/04/404446.html",
        "excerpt": "首个世界统一模型，来了",
    },
    {
        "title": "从GPU到Token：AI基础设施竞争逻辑重构",
        "link": "https://www.qbitai.com/2026/04/404440.html",
        "excerpt": "商汤大装置已实践三年",
    },
    {
        "title": "2026萤石品牌新品发布会：驭智向前锚定长期主义，AI驱动多点开花",
        "link": "https://www.qbitai.com/2026/04/404420.html",
        "excerpt": "发布安全白皮书与全系AI新品",
    },
    {
        "title": "单Agent时代结束，AI们开始组团上班",
        "link": "https://www.qbitai.com/2026/04/404130.html",
        "excerpt": "Kimi K2.6来了！",
    },
    {
        "title": "前小鹏汽车自动驾驶一号位李力耘出任众擎CTO，加速打造具身大脑",
        "link": "https://www.qbitai.com/2026/04/404124.html",
        "excerpt": "将自动驾驶领域成熟的工业化AI打法、高效数据飞轮与工程部署能力引入具身智能赛道。",
    },
    {
        "title": "5月20日，马上AI起来！中国AIGC产业峰会报名已启动｜首波嘉宾官宣",
        "link": "https://www.qbitai.com/2026/04/404096.html",
        "excerpt": "欢迎报名，北京线下见！",
    },
    {
        "title": "物理优先+VLA闭环进化：高德ABot-World世界模型，破解具身智能零样本泛化难题",
        "link": "https://www.qbitai.com/2026/04/404086.html",
        "excerpt": "高精渲染引擎，解决数据稀缺。",
    },
]


def main():
    admin = User.objects.filter(role="admin").first() or User.objects.filter(role="author").first()
    if not admin:
        raise RuntimeError("No admin/author user found")

    category, _ = Category.objects.get_or_create(
        name="量子位精选",
        defaults={"description": "量子位公开资讯整理导入"},
    )
    tag_q, _ = Tag.objects.get_or_create(name="量子位")
    tag_ai, _ = Tag.objects.get_or_create(name="AI资讯")

    created = 0
    updated = 0

    for item in ARTICLES:
        content = f"""# {item['title']}

## 内容摘要

{item['excerpt']}

## 整理说明

本文为量子位公开文章的站内整理稿，用于博客演示、检索和 RAG 知识库构建。为避免整篇转载，这里仅保留标题、摘要信息和来源链接。

## 原文链接

- 来源站点：量子位
- 原文地址：{item['link']}

## 推荐阅读

如果你对该主题感兴趣，建议点击原文继续阅读完整报道与上下文细节。
""".strip()

        article, is_created = Article.objects.get_or_create(
            title=item["title"],
            defaults={
                "author": admin,
                "category": category,
                "excerpt": item["excerpt"],
                "content": content,
                "status": Article.Status.PUBLISHED,
                "is_featured": False,
                "published_at": timezone.now(),
            },
        )
        if not is_created:
            article.author = admin
            article.category = category
            article.excerpt = item["excerpt"]
            article.content = content
            article.status = Article.Status.PUBLISHED
            article.save()
            updated += 1
        else:
            created += 1
        article.tags.set([tag_q, tag_ai])

    print(
        {
            "created": created,
            "updated": updated,
            "total": len(ARTICLES),
            "count_in_db": Article.objects.filter(category=category).count(),
            "author": admin.username,
        }
    )


if __name__ == "__main__":
    main()

<script setup>
import {
  EyeOutlined,
  HeartOutlined,
  MessageOutlined,
  StarOutlined,
} from '@ant-design/icons-vue'

defineProps({
  article: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <a-card hoverable class="article-card" :body-style="{ padding: '22px 24px' }">
    <div class="article-head">
      <div class="article-main">
        <router-link :to="`/articles/${article.slug}`" class="article-title">
          {{ article.title }}
        </router-link>
        <div class="article-submeta muted">
          <span>作者：{{ article.author?.username || '未知作者' }}</span>
          <span>分类：{{ article.category?.name || '未分类' }}</span>
          <span>{{ article.published_at || article.created_at }}</span>
        </div>
      </div>
      <div class="article-badges">
        <a-tag v-if="article.is_featured" color="gold">推荐</a-tag>
        <a-tag :color="article.status === 'published' ? 'green' : 'orange'">
          {{ article.status }}
        </a-tag>
      </div>
    </div>

    <a-space wrap size="small" class="card-meta">
      <a-tag v-for="tag in article.tags" :key="tag.id">{{ tag.name }}</a-tag>
    </a-space>

    <p class="excerpt">{{ article.excerpt || '暂无摘要，点击阅读全文。' }}</p>

    <div class="footer-meta">
      <span><EyeOutlined /> {{ article.view_count }}</span>
      <span><HeartOutlined /> {{ article.likes_count }}</span>
      <span><StarOutlined /> {{ article.favorites_count }}</span>
      <span><MessageOutlined /> {{ article.comments_count }}</span>
    </div>
  </a-card>
</template>

<style scoped>
.article-card {
  border-radius: 16px;
}

.article-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}

.article-main {
  min-width: 0;
  flex: 1;
}

.article-title {
  display: inline-block;
  font-size: 24px;
  line-height: 1.35;
  font-weight: 700;
  color: #111827;
  margin-bottom: 10px;
}

.article-title:hover {
  color: #1677ff;
}

.article-submeta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
  font-size: 13px;
}

.article-badges {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.card-meta {
  margin-bottom: 12px;
}

.excerpt {
  margin: 0 0 14px;
  color: #4b5563;
  line-height: 1.75;
}

.footer-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  color: #6b7280;
}

.footer-meta span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

@media (max-width: 768px) {
  .article-head {
    flex-direction: column;
  }

  .article-title {
    font-size: 20px;
  }

  .article-badges {
    justify-content: flex-start;
  }
}
</style>

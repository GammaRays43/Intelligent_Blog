<script setup>
import { onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import ArticleCard from '../components/ArticleCard.vue'
import request from '../utils/request'

const loading = ref(false)
const articles = ref([])
const pagination = ref({ count: 0, page: 1, pageSize: 10 })
const filters = ref({ q: '', category: '', tag: '' })

async function loadArticles(page = 1) {
  loading.value = true
  try {
    const { data } = await request.get('/api/articles/', {
      params: { page, ...filters.value },
    })
    articles.value = data.results || []
    pagination.value = {
      count: data.count || 0,
      page,
      pageSize: 10,
    }
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadArticles()
})
</script>

<template>
  <div class="page-container">
    <div class="page-card">
      <a-row :gutter="16">
        <a-col :xs="24" :md="10">
          <a-input v-model:value="filters.q" placeholder="搜索标题、摘要、内容" @pressEnter="loadArticles(1)" />
        </a-col>
        <a-col :xs="24" :md="6">
          <a-input v-model:value="filters.category" placeholder="分类 slug" />
        </a-col>
        <a-col :xs="24" :md="4">
          <a-input v-model:value="filters.tag" placeholder="标签 slug" />
        </a-col>
        <a-col :xs="24" :md="4">
          <a-button type="primary" block @click="loadArticles(1)">搜索</a-button>
        </a-col>
      </a-row>
    </div>

    <div class="list-header">
      <h2 class="section-title" style="margin-bottom: 0">最新文章</h2>
      <span class="muted">共 {{ pagination.count }} 篇</span>
    </div>

    <a-spin :spinning="loading">
      <div class="article-list">
        <div v-for="article in articles" :key="article.id" class="article-row">
          <ArticleCard :article="article" />
        </div>
      </div>
    </a-spin>

    <div class="page-card" style="margin-top: 8px" v-if="pagination.count > pagination.pageSize">
      <a-pagination
        :current="pagination.page"
        :total="pagination.count"
        :page-size="pagination.pageSize"
        show-less-items
        @change="loadArticles"
      />
    </div>
  </div>
</template>

<style scoped>
.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 22px 0 14px;
}

.article-list {
  display: grid;
  gap: 16px;
}

.article-row {
  width: 100%;
}

@media (max-width: 768px) {
  .list-header {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

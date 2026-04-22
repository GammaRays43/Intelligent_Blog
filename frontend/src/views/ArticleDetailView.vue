<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { message } from 'ant-design-vue'
import {
  HeartOutlined,
  MessageOutlined,
  StarOutlined,
} from '@ant-design/icons-vue'
import MarkdownPreview from '../components/MarkdownPreview.vue'
import request from '../utils/request'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const authStore = useAuthStore()
authStore.hydrate()

const article = ref(null)
const comments = ref([])
const loading = ref(false)
const commentLoading = ref(false)
const commentForm = reactive({ content: '' })
const qa = reactive({ question: '', answer: '', loading: false })

const canInteract = computed(() => authStore.isAuthenticated)

async function loadDetail() {
  loading.value = true
  try {
    const [{ data: articleData }, { data: commentData }] = await Promise.all([
      request.get(`/api/articles/${route.params.slug}/`),
      request.get(`/api/articles/${route.params.slug}/comments/`),
    ])
    article.value = articleData
    comments.value = commentData
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function submitComment() {
  if (!commentForm.content.trim()) return
  commentLoading.value = true
  try {
    await request.post(`/api/articles/${route.params.slug}/comments/`, {
      content: commentForm.content,
    })
    message.success('评论已提交')
    commentForm.content = ''
    await loadDetail()
  } catch (error) {
    message.error(error.message)
  } finally {
    commentLoading.value = false
  }
}

async function toggleAction(action, method) {
  try {
    await request({
      url: `/api/articles/${route.params.slug}/${action}/`,
      method,
    })
    await loadDetail()
  } catch (error) {
    message.error(error.message)
  }
}

async function askQuestion() {
  if (!qa.question.trim()) return
  qa.loading = true
  try {
    const { data } = await request.post('/api/ai/qa/', {
      question: qa.question,
      article_id: article.value.id,
      top_k: 3,
    })
    qa.answer = data.answer
  } catch (error) {
    message.error(error.message)
  } finally {
    qa.loading = false
  }
}

onMounted(loadDetail)
</script>

<template>
  <div class="page-container">
    <a-spin :spinning="loading">
      <template v-if="article">
        <div class="page-card">
          <a-space wrap size="small" style="margin-bottom: 12px">
            <a-tag>{{ article.category?.name || '未分类' }}</a-tag>
            <a-tag v-for="tag in article.tags" :key="tag.id">{{ tag.name }}</a-tag>
            <a-tag color="gold" v-if="article.is_featured">推荐</a-tag>
          </a-space>
          <h1 style="margin: 0 0 12px; color: #111827">{{ article.title }}</h1>
          <p class="muted" style="margin-bottom: 20px">
            作者：{{ article.author?.username }} · 浏览 {{ article.view_count }} · 发布时间
            {{ article.published_at || article.created_at }}
          </p>
          <a-space wrap style="margin-bottom: 20px">
            <a-button
              :type="article.is_liked ? 'primary' : 'default'"
              @click="toggleAction('like', article.is_liked ? 'delete' : 'post')"
            >
              <HeartOutlined /> 点赞 {{ article.likes_count }}
            </a-button>
            <a-button
              :type="article.is_favorited ? 'primary' : 'default'"
              ghost
              @click="toggleAction('favorite', article.is_favorited ? 'delete' : 'post')"
            >
              <StarOutlined /> 收藏 {{ article.favorites_count }}
            </a-button>
            <a-tag><MessageOutlined /> 评论 {{ article.comments_count }}</a-tag>
          </a-space>
          <MarkdownPreview :content="article.content" />
        </div>

        <a-row :gutter="20" style="margin-top: 20px">
          <a-col :xs="24" :xl="14">
            <div class="page-card">
              <h3 class="section-title">评论区</h3>
              <a-empty v-if="!comments.length" description="暂无评论" />
              <a-list v-else :data-source="comments">
                <template #renderItem="{ item }">
                  <a-list-item>
                    <a-comment
                      :author="item.user?.username"
                      :content="item.content"
                      :datetime="item.created_at"
                    >
                      <template #actions>
                        <span>状态：{{ item.status }}</span>
                      </template>
                    </a-comment>
                  </a-list-item>
                </template>
              </a-list>
              <a-divider />
              <a-alert
                v-if="!canInteract"
                type="info"
                show-icon
                message="登录后才能发表评论。"
                style="margin-bottom: 12px"
              />
              <a-textarea
                v-model:value="commentForm.content"
                :rows="4"
                placeholder="写下你的评论..."
              />
              <a-button
                type="primary"
                style="margin-top: 12px"
                :disabled="!canInteract"
                :loading="commentLoading"
                @click="submitComment"
              >
                提交评论
              </a-button>
            </div>
          </a-col>
          <a-col :xs="24" :xl="10">
            <div class="page-card">
              <h3 class="section-title">文章智能问答</h3>
              <a-textarea
                v-model:value="qa.question"
                :rows="5"
                placeholder="例如：这篇文章中 RAG 是如何实现的？"
              />
              <a-button
                type="primary"
                style="margin-top: 12px"
                :loading="qa.loading"
                :disabled="!canInteract"
                @click="askQuestion"
              >
                提问
              </a-button>
              <a-alert
                v-if="!canInteract"
                style="margin-top: 12px"
                type="info"
                show-icon
                message="登录后可使用智能问答。"
              />
              <a-divider />
              <div v-if="qa.answer">
                <h4 style="margin-top: 0">AI 回答</h4>
                <p style="white-space: pre-wrap">{{ qa.answer }}</p>
              </div>
              <a-empty v-else description="提问后将在这里显示答案" />
            </div>
          </a-col>
        </a-row>
      </template>
    </a-spin>
  </div>
</template>

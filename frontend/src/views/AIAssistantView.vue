<script setup>
import { computed, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import request from '../utils/request'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
authStore.hydrate()

const summaryForm = reactive({ content: '' })
const translationForm = reactive({ content: '', source_lang: 'auto', target_lang: 'zh' })
const qaForm = reactive({ question: '', top_k: 4 })
const outputs = reactive({ summary: '', translation: '', answer: '' })
const ragStatus = ref(null)
const loading = reactive({
  summary: false,
  translation: false,
  qa: false,
  rag: false,
})

const canManageRag = computed(() => ['admin', 'author'].includes(authStore.user?.role))

async function summarize() {
  loading.summary = true
  try {
    const { data } = await request.post('/api/ai/summarize/', summaryForm)
    outputs.summary = data.summary
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.summary = false
  }
}

async function translate() {
  loading.translation = true
  try {
    const { data } = await request.post('/api/ai/translate/', translationForm)
    outputs.translation = data.translated_text
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.translation = false
  }
}

async function ask() {
  loading.qa = true
  try {
    const { data } = await request.post('/api/ai/qa/', qaForm)
    outputs.answer = data.answer
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.qa = false
  }
}

async function fetchRagStatus() {
  if (!canManageRag.value) return
  loading.rag = true
  try {
    const { data } = await request.get('/api/ai/rag/status/')
    ragStatus.value = data
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.rag = false
  }
}

async function syncRag() {
  loading.rag = true
  try {
    const { data } = await request.post('/api/ai/rag/sync/')
    message.success(`RAG 已同步，文章数 ${data.documents_count}`)
    await fetchRagStatus()
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.rag = false
  }
}

fetchRagStatus()
</script>

<template>
  <div class="page-container">
    <a-row :gutter="20">
      <a-col :xs="24" :xl="16">
        <div class="page-card" style="margin-bottom: 20px">
          <h2 class="section-title">文章摘要</h2>
          <a-textarea v-model:value="summaryForm.content" :rows="6" placeholder="输入需要生成摘要的内容" />
          <a-button type="primary" style="margin-top: 12px" :loading="loading.summary" @click="summarize">
            生成摘要
          </a-button>
          <a-alert v-if="outputs.summary" style="margin-top: 16px" type="success" :message="outputs.summary" />
        </div>

        <div class="page-card" style="margin-bottom: 20px">
          <h2 class="section-title">技术翻译</h2>
          <a-textarea
            v-model:value="translationForm.content"
            :rows="6"
            placeholder="输入需要翻译的技术内容"
          />
          <a-row :gutter="12" style="margin-top: 12px">
            <a-col :span="8">
              <a-input v-model:value="translationForm.source_lang" placeholder="源语言" />
            </a-col>
            <a-col :span="8">
              <a-input v-model:value="translationForm.target_lang" placeholder="目标语言" />
            </a-col>
            <a-col :span="8">
              <a-button type="primary" block :loading="loading.translation" @click="translate">
                开始翻译
              </a-button>
            </a-col>
          </a-row>
          <a-alert
            v-if="outputs.translation"
            style="margin-top: 16px"
            type="info"
            :message="outputs.translation"
          />
        </div>

        <div class="page-card">
          <h2 class="section-title">全局智能问答</h2>
          <a-textarea
            v-model:value="qaForm.question"
            :rows="5"
            placeholder="例如：平台如何实现基于博客文章的 RAG 问答？"
          />
          <a-input-number
            v-model:value="qaForm.top_k"
            :min="1"
            :max="8"
            style="margin-top: 12px; width: 140px"
          />
          <div>
            <a-button type="primary" style="margin-top: 12px" :loading="loading.qa" @click="ask">提问</a-button>
          </div>
          <a-alert v-if="outputs.answer" style="margin-top: 16px" type="success" :message="outputs.answer" />
        </div>
      </a-col>

      <a-col :xs="24" :xl="8">
        <div class="page-card">
          <h2 class="section-title">RAG 状态</h2>
          <a-alert
            v-if="!canManageRag"
            type="info"
            show-icon
            message="当前仅作者或管理员可查看和同步 RAG 状态。"
          />
          <template v-else>
            <a-space style="margin-bottom: 12px">
              <a-button @click="fetchRagStatus" :loading="loading.rag">刷新状态</a-button>
              <a-button type="primary" @click="syncRag" :loading="loading.rag">同步知识库</a-button>
            </a-space>
            <a-descriptions v-if="ragStatus" :column="1" bordered size="small">
              <a-descriptions-item label="检索模式">{{ ragStatus.retriever }}</a-descriptions-item>
              <a-descriptions-item label="Embedding 后端">{{ ragStatus.embedding_backend }}</a-descriptions-item>
              <a-descriptions-item label="FAISS 可用">{{ ragStatus.faiss_available }}</a-descriptions-item>
              <a-descriptions-item label="LLM 提供方">{{ ragStatus.llm_provider }}</a-descriptions-item>
              <a-descriptions-item label="LLM 模型">{{ ragStatus.llm_model }}</a-descriptions-item>
              <a-descriptions-item label="已启用 LLM">{{ ragStatus.llm_enabled }}</a-descriptions-item>
              <a-descriptions-item label="文章数">{{ ragStatus.documents_count }}</a-descriptions-item>
              <a-descriptions-item label="分块数">{{ ragStatus.chunks_count }}</a-descriptions-item>
            </a-descriptions>
          </template>
        </div>
      </a-col>
    </a-row>
  </div>
</template>

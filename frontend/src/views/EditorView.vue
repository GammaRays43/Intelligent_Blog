<script setup>
import { reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRouter } from 'vue-router'
import MarkdownPreview from '../components/MarkdownPreview.vue'
import request from '../utils/request'

const router = useRouter()
const submitting = ref(false)
const form = reactive({
  title: '',
  category: null,
  tag_ids_text: '',
  excerpt: '',
  content: '# 新文章\n\n请输入 Markdown 内容',
  cover_image: '',
  status: 'published',
  is_featured: false,
})

async function submitArticle() {
  submitting.value = true
  try {
    const payload = {
      title: form.title,
      category: form.category || null,
      tag_ids: form.tag_ids_text
        .split(',')
        .map((item) => Number(item.trim()))
        .filter(Boolean),
      excerpt: form.excerpt,
      content: form.content,
      cover_image: form.cover_image,
      status: form.status,
      is_featured: form.is_featured,
    }
    const { data } = await request.post('/api/articles/', payload)
    message.success('文章发布成功')
    form.title = ''
    form.category = null
    form.tag_ids_text = ''
    form.excerpt = ''
    form.content = '# 新文章\n\n请输入 Markdown 内容'
    form.cover_image = ''
    form.status = 'published'
    form.is_featured = false
    if (data?.slug) {
      router.push(`/articles/${data.slug}`)
    }
  } catch (error) {
    message.error(error.message)
  } finally {
    submitting.value = false
  }
}

async function handleArticleSubmit(event) {
  event?.preventDefault?.()
  await submitArticle()
}
</script>

<template>
  <div class="page-container">
    <a-row :gutter="20">
      <a-col :xs="24" :xl="12">
        <div class="page-card">
          <h2 class="section-title">发布文章</h2>
          <a-form layout="vertical" @submit="handleArticleSubmit">
            <a-form-item label="标题"><a-input v-model:value="form.title" /></a-form-item>
            <a-row :gutter="12">
              <a-col :span="12">
                <a-form-item label="分类 ID">
                  <a-input-number v-model:value="form.category" style="width: 100%" />
                </a-form-item>
              </a-col>
              <a-col :span="12">
                <a-form-item label="标签 ID 列表">
                  <a-input v-model:value="form.tag_ids_text" placeholder="如 1,2,3" />
                </a-form-item>
              </a-col>
            </a-row>
            <a-form-item label="摘要"><a-textarea v-model:value="form.excerpt" :rows="3" /></a-form-item>
            <a-form-item label="封面地址"><a-input v-model:value="form.cover_image" /></a-form-item>
            <a-row :gutter="12">
              <a-col :span="12">
                <a-form-item label="状态">
                  <a-select
                    v-model:value="form.status"
                    :options="[
                      { value: 'published', label: '已发布' },
                      { value: 'draft', label: '草稿' },
                    ]"
                  />
                </a-form-item>
              </a-col>
              <a-col :span="12">
                <a-form-item label="是否推荐">
                  <a-switch v-model:checked="form.is_featured" />
                </a-form-item>
              </a-col>
            </a-row>
            <a-form-item label="Markdown 内容">
              <a-textarea v-model:value="form.content" :rows="18" />
            </a-form-item>
            <a-button type="primary" html-type="submit" :loading="submitting">提交文章</a-button>
          </a-form>
        </div>
      </a-col>
      <a-col :xs="24" :xl="12">
        <div class="page-card">
          <h2 class="section-title">预览</h2>
          <MarkdownPreview :content="form.content" />
        </div>
      </a-col>
    </a-row>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message, Modal } from 'ant-design-vue'
import request from '../utils/request'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
authStore.hydrate()

const loading = ref(false)
const articles = ref([])
const categories = ref([])
const tags = ref([])
const filters = reactive({
  q: '',
  status: '',
})
const categoryForm = reactive({ name: '', description: '' })
const tagForm = reactive({ name: '' })
const editVisible = ref(false)
const savingArticle = ref(false)
const currentSlug = ref('')
const articleForm = reactive({
  title: '',
  category: null,
  tag_ids_text: '',
  excerpt: '',
  content: '',
  cover_image: '',
  status: 'published',
  is_featured: false,
})

const articleColumns = computed(() => [
  { title: '标题', dataIndex: 'title', key: 'title' },
  { title: '状态', dataIndex: 'status', key: 'status' },
  { title: '浏览', dataIndex: 'view_count', key: 'view_count' },
  { title: '点赞', dataIndex: 'likes_count', key: 'likes_count' },
  { title: '收藏', dataIndex: 'favorites_count', key: 'favorites_count' },
  { title: '评论', dataIndex: 'comments_count', key: 'comments_count' },
])

async function loadAll() {
  loading.value = true
  try {
    const [articlesRes, categoriesRes, tagsRes] = await Promise.all([
      request.get('/api/articles/', {
        params: {
          q: filters.q || undefined,
          status: filters.status || undefined,
        },
      }),
      request.get('/api/categories/'),
      request.get('/api/tags/'),
    ])
    articles.value = articlesRes.data.results || []
    categories.value = categoriesRes.data.results || categoriesRes.data || []
    tags.value = tagsRes.data.results || tagsRes.data || []
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function createCategory() {
  try {
    await request.post('/api/categories/', categoryForm)
    message.success('分类已创建')
    categoryForm.name = ''
    categoryForm.description = ''
    await loadAll()
  } catch (error) {
    message.error(error.message)
  }
}

async function handleCreateCategorySubmit(event) {
  event?.preventDefault?.()
  await createCategory()
}

async function createTag() {
  try {
    await request.post('/api/tags/', tagForm)
    message.success('标签已创建')
    tagForm.name = ''
    await loadAll()
  } catch (error) {
    message.error(error.message)
  }
}

async function handleCreateTagSubmit(event) {
  event?.preventDefault?.()
  await createTag()
}

function confirmDeleteArticle(record) {
  Modal.confirm({
    title: '确认删除文章？',
    content: `将删除《${record.title}》`,
    async onOk() {
      try {
        await request.delete(`/api/articles/${record.slug}/`)
        message.success('文章已删除')
        await loadAll()
      } catch (error) {
        message.error(error.message)
      }
    },
  })
}

function confirmDeleteCategory(record) {
  Modal.confirm({
    title: '确认删除分类？',
    content: `将删除分类 ${record.name}`,
    async onOk() {
      try {
        await request.delete(`/api/categories/${record.slug}/`)
        message.success('分类已删除')
        await loadAll()
      } catch (error) {
        message.error(error.message)
      }
    },
  })
}

function confirmDeleteTag(record) {
  Modal.confirm({
    title: '确认删除标签？',
    content: `将删除标签 ${record.name}`,
    async onOk() {
      try {
        await request.delete(`/api/tags/${record.slug}/`)
        message.success('标签已删除')
        await loadAll()
      } catch (error) {
        message.error(error.message)
      }
    },
  })
}

onMounted(loadAll)

async function openEditArticle(record) {
  try {
    const { data } = await request.get(`/api/articles/${record.slug}/`)
    currentSlug.value = data.slug
    articleForm.title = data.title || ''
    articleForm.category = data.category?.id || null
    articleForm.tag_ids_text = (data.tags || []).map((tag) => tag.id).join(',')
    articleForm.excerpt = data.excerpt || ''
    articleForm.content = data.content || ''
    articleForm.cover_image = data.cover_image || ''
    articleForm.status = data.status || 'published'
    articleForm.is_featured = Boolean(data.is_featured)
    editVisible.value = true
  } catch (error) {
    message.error(error.message)
  }
}

function resetArticleForm() {
  currentSlug.value = ''
  articleForm.title = ''
  articleForm.category = null
  articleForm.tag_ids_text = ''
  articleForm.excerpt = ''
  articleForm.content = ''
  articleForm.cover_image = ''
  articleForm.status = 'published'
  articleForm.is_featured = false
}

async function updateArticle() {
  savingArticle.value = true
  try {
    const payload = {
      title: articleForm.title,
      category: articleForm.category || null,
      tag_ids: articleForm.tag_ids_text
        .split(',')
        .map((item) => Number(item.trim()))
        .filter(Boolean),
      excerpt: articleForm.excerpt,
      content: articleForm.content,
      cover_image: articleForm.cover_image,
      status: articleForm.status,
      is_featured: articleForm.is_featured,
    }
    await request.patch(`/api/articles/${currentSlug.value}/`, payload)
    message.success('文章已更新')
    editVisible.value = false
    resetArticleForm()
    await loadAll()
  } catch (error) {
    message.error(error.message)
  } finally {
    savingArticle.value = false
  }
}

async function handleUpdateArticleSubmit(event) {
  event?.preventDefault?.()
  await updateArticle()
}
</script>

<template>
  <div class="page-container">
    <div class="page-card" style="margin-bottom: 20px">
      <h2 class="section-title">内容管理</h2>
      <a-row :gutter="12">
        <a-col :xs="24" :md="12">
          <a-input v-model:value="filters.q" placeholder="搜索文章" @pressEnter="loadAll" />
        </a-col>
        <a-col :xs="24" :md="6">
          <a-select
            v-model:value="filters.status"
            allow-clear
            placeholder="文章状态"
            :options="[
              { value: 'published', label: '已发布' },
              { value: 'draft', label: '草稿' },
            ]"
            style="width: 100%"
          />
        </a-col>
        <a-col :xs="24" :md="6">
          <a-button type="primary" block @click="loadAll">刷新列表</a-button>
        </a-col>
      </a-row>
    </div>

    <a-spin :spinning="loading">
      <a-row :gutter="20">
        <a-col :xs="24" :xl="15">
          <div class="page-card">
            <h3 class="section-title">文章列表</h3>
            <a-table :data-source="articles" :columns="articleColumns" :pagination="false" row-key="id">
              <template #bodyCell="{ column, record }">
                <template v-if="column.key === 'title'">
                  <router-link :to="`/articles/${record.slug}`">{{ record.title }}</router-link>
                </template>
              </template>
              <template #expandedRowRender="{ record }">
                <a-space wrap>
                  <a-tag>{{ record.category?.name || '未分类' }}</a-tag>
                  <a-tag v-for="tag in record.tags" :key="tag.id">{{ tag.name }}</a-tag>
                </a-space>
                <p class="muted" style="margin: 12px 0 0">{{ record.excerpt || '暂无摘要' }}</p>
                <a-space style="margin-top: 12px">
                  <router-link :to="`/articles/${record.slug}`">
                    <a-button size="small">查看</a-button>
                  </router-link>
                  <a-button size="small" type="primary" ghost @click="openEditArticle(record)">
                    编辑
                  </a-button>
                  <a-button danger size="small" @click="confirmDeleteArticle(record)">删除</a-button>
                </a-space>
              </template>
            </a-table>
          </div>
        </a-col>

        <a-col :xs="24" :xl="9">
          <div class="page-card" style="margin-bottom: 20px">
            <h3 class="section-title">分类管理</h3>
            <a-form layout="vertical" @submit="handleCreateCategorySubmit">
              <a-form-item label="分类名称">
                <a-input v-model:value="categoryForm.name" />
              </a-form-item>
              <a-form-item label="分类描述">
                <a-textarea v-model:value="categoryForm.description" :rows="3" />
              </a-form-item>
              <a-button type="primary" html-type="submit">新增分类</a-button>
            </a-form>
            <a-divider />
            <a-list :data-source="categories" size="small" bordered>
              <template #renderItem="{ item }">
                <a-list-item>
                  <a-space style="justify-content: space-between; width: 100%">
                    <span>{{ item.name }}</span>
                    <a-button danger type="link" @click="confirmDeleteCategory(item)">删除</a-button>
                  </a-space>
                </a-list-item>
              </template>
            </a-list>
          </div>

          <div class="page-card">
            <h3 class="section-title">标签管理</h3>
            <a-form layout="vertical" @submit="handleCreateTagSubmit">
              <a-form-item label="标签名称">
                <a-input v-model:value="tagForm.name" />
              </a-form-item>
              <a-button type="primary" html-type="submit">新增标签</a-button>
            </a-form>
            <a-divider />
            <a-list :data-source="tags" size="small" bordered>
              <template #renderItem="{ item }">
                <a-list-item>
                  <a-space style="justify-content: space-between; width: 100%">
                    <span>{{ item.name }}</span>
                    <a-button danger type="link" @click="confirmDeleteTag(item)">删除</a-button>
                  </a-space>
                </a-list-item>
              </template>
            </a-list>
          </div>
        </a-col>
      </a-row>
    </a-spin>

    <a-drawer
      v-model:open="editVisible"
      title="编辑文章"
      width="720"
      @close="resetArticleForm"
    >
      <a-form layout="vertical" @submit="handleUpdateArticleSubmit">
        <a-form-item label="标题">
          <a-input v-model:value="articleForm.title" />
        </a-form-item>
        <a-row :gutter="12">
          <a-col :span="12">
            <a-form-item label="分类 ID">
              <a-input-number v-model:value="articleForm.category" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="标签 ID 列表">
              <a-input v-model:value="articleForm.tag_ids_text" placeholder="如 1,2,3" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-form-item label="摘要">
          <a-textarea v-model:value="articleForm.excerpt" :rows="3" />
        </a-form-item>
        <a-form-item label="封面地址">
          <a-input v-model:value="articleForm.cover_image" />
        </a-form-item>
        <a-row :gutter="12">
          <a-col :span="12">
            <a-form-item label="状态">
              <a-select
                v-model:value="articleForm.status"
                :options="[
                  { value: 'published', label: '已发布' },
                  { value: 'draft', label: '草稿' },
                ]"
              />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="是否推荐">
              <a-switch v-model:checked="articleForm.is_featured" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-form-item label="Markdown 内容">
          <a-textarea v-model:value="articleForm.content" :rows="16" />
        </a-form-item>
        <a-space>
          <a-button @click="editVisible = false">取消</a-button>
          <a-button type="primary" html-type="submit" :loading="savingArticle">保存修改</a-button>
        </a-space>
      </a-form>
    </a-drawer>
  </div>
</template>

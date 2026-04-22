<script setup>
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import ArticleCard from '../components/ArticleCard.vue'
import request from '../utils/request'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
authStore.hydrate()

const profileForm = reactive({
  email: '',
  first_name: '',
  last_name: '',
  bio: '',
  avatar: '',
})
const loading = ref(false)
const favorites = ref([])
const liked = ref([])

async function loadData() {
  loading.value = true
  try {
    const [profile, favoritesRes, likedRes] = await Promise.all([
      authStore.fetchProfile(),
      request.get('/api/articles/favorites/'),
      request.get('/api/articles/liked/'),
    ])
    Object.assign(profileForm, profile)
    favorites.value = favoritesRes.data.results || []
    liked.value = likedRes.data.results || []
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function saveProfile() {
  try {
    await authStore.updateProfile(profileForm)
  } catch (error) {
    message.error(error.message)
  }
}

async function handleProfileSubmit(event) {
  event?.preventDefault?.()
  await saveProfile()
}

onMounted(loadData)
</script>

<template>
  <div class="page-container">
    <a-spin :spinning="loading">
      <a-row :gutter="20">
        <a-col :xs="24" :xl="8">
          <div class="page-card">
            <h2 class="section-title">个人资料</h2>
            <a-form layout="vertical" @submit="handleProfileSubmit">
              <a-form-item label="用户名"><a-input :value="authStore.user?.username" disabled /></a-form-item>
              <a-form-item label="邮箱"><a-input v-model:value="profileForm.email" /></a-form-item>
              <a-form-item label="名"><a-input v-model:value="profileForm.first_name" /></a-form-item>
              <a-form-item label="姓"><a-input v-model:value="profileForm.last_name" /></a-form-item>
              <a-form-item label="头像地址"><a-input v-model:value="profileForm.avatar" /></a-form-item>
              <a-form-item label="简介"><a-textarea v-model:value="profileForm.bio" :rows="4" /></a-form-item>
              <a-button type="primary" html-type="submit">保存资料</a-button>
            </a-form>
          </div>
        </a-col>
        <a-col :xs="24" :xl="16">
          <div class="page-card" style="margin-bottom: 20px">
            <h2 class="section-title">我的收藏</h2>
            <a-empty v-if="!favorites.length" description="暂无收藏" />
            <a-row v-else :gutter="16">
              <a-col
                v-for="article in favorites"
                :key="article.id"
                :xs="24"
                :md="12"
                style="margin-bottom: 16px"
              >
                <ArticleCard :article="article" />
              </a-col>
            </a-row>
          </div>
          <div class="page-card">
            <h2 class="section-title">我点赞的文章</h2>
            <a-empty v-if="!liked.length" description="暂无点赞" />
            <a-row v-else :gutter="16">
              <a-col
                v-for="article in liked"
                :key="article.id"
                :xs="24"
                :md="12"
                style="margin-bottom: 16px"
              >
                <ArticleCard :article="article" />
              </a-col>
            </a-row>
          </div>
        </a-col>
      </a-row>
    </a-spin>
  </div>
</template>

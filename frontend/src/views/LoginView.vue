<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
const route = useRoute()
const router = useRouter()
const activeKey = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({
  username: '',
  email: '',
  password: '',
  first_name: '',
  last_name: '',
})

async function submitLogin() {
  loading.value = true
  try {
    await authStore.login(loginForm)
    await authStore.fetchProfile()
    router.push(route.query.redirect || '/')
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleLoginSubmit(event) {
  event?.preventDefault?.()
  await submitLogin()
}

async function submitRegister() {
  loading.value = true
  try {
    await authStore.register(registerForm)
    router.push('/')
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleRegisterSubmit(event) {
  event?.preventDefault?.()
  await submitRegister()
}
</script>

<template>
  <div class="auth-shell">
    <a-card style="width: 100%; max-width: 520px; border-radius: 20px">
      <a-space direction="vertical" size="small" style="margin-bottom: 20px">
        <h2 style="margin: 0">欢迎使用智能技术博客平台</h2>
        <span class="muted">登录后可使用点赞、收藏、评论、AI 问答与后台管理等功能。</span>
      </a-space>

      <a-tabs v-model:activeKey="activeKey">
        <a-tab-pane key="login" tab="登录">
          <a-form layout="vertical" @submit="handleLoginSubmit">
            <a-form-item label="用户名" name="username">
              <a-input v-model:value="loginForm.username" />
            </a-form-item>
            <a-form-item label="密码" name="password">
              <a-input-password v-model:value="loginForm.password" />
            </a-form-item>
            <a-button type="primary" block html-type="submit" :loading="loading">登录</a-button>
          </a-form>
        </a-tab-pane>
        <a-tab-pane key="register" tab="注册">
          <a-form layout="vertical" @submit="handleRegisterSubmit">
            <a-row :gutter="12">
              <a-col :span="12">
                <a-form-item label="用户名" name="username"><a-input v-model:value="registerForm.username" /></a-form-item>
              </a-col>
              <a-col :span="12">
                <a-form-item label="邮箱" name="email"><a-input v-model:value="registerForm.email" /></a-form-item>
              </a-col>
            </a-row>
            <a-row :gutter="12">
              <a-col :span="12">
                <a-form-item label="名" name="first_name"><a-input v-model:value="registerForm.first_name" /></a-form-item>
              </a-col>
              <a-col :span="12">
                <a-form-item label="姓" name="last_name"><a-input v-model:value="registerForm.last_name" /></a-form-item>
              </a-col>
            </a-row>
            <a-form-item label="密码" name="password"><a-input-password v-model:value="registerForm.password" /></a-form-item>
            <a-button type="primary" block html-type="submit" :loading="loading">注册并登录</a-button>
          </a-form>
        </a-tab-pane>
      </a-tabs>
    </a-card>
  </div>
</template>

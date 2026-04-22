<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BookOutlined,
  DashboardOutlined,
  EditOutlined,
  MessageOutlined,
  SettingOutlined,
  RobotOutlined,
  UserOutlined,
} from '@ant-design/icons-vue'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
authStore.hydrate()

const route = useRoute()
const router = useRouter()

const selectedKeys = computed(() => [route.name || 'home'])

const menuItems = computed(() => {
  const items = [
    { key: 'home', label: '首页', icon: BookOutlined, path: '/' },
    { key: 'ai', label: 'AI 助手', icon: RobotOutlined, path: '/ai' },
  ]

  if (authStore.isManager) {
    items.push({ key: 'editor', label: '发布文章', icon: EditOutlined, path: '/editor' })
    items.push({ key: 'manage', label: '内容管理', icon: SettingOutlined, path: '/manage' })
    items.push({ key: 'moderation', label: '评论审核', icon: MessageOutlined, path: '/moderation' })
    items.push({ key: 'dashboard', label: '后台统计', icon: DashboardOutlined, path: '/dashboard' })
  }

  if (authStore.isAuthenticated) {
    items.push({ key: 'profile', label: '个人中心', icon: UserOutlined, path: '/profile' })
  }

  return items
})

function navigate(item) {
  router.push(item.path)
}

function logout() {
  authStore.logout()
  router.push('/login')
}
</script>

<template>
  <a-layout style="min-height: 100vh">
    <a-layout-header class="header">
      <div class="header-inner">
        <div class="brand" @click="$router.push('/')">
          <span class="brand-badge">AI</span>
          <div>
            <div class="brand-title">智能技术博客平台</div>
            <div class="brand-subtitle">Vue3 + Django + DeepSeek</div>
          </div>
        </div>

        <a-menu mode="horizontal" :selected-keys="selectedKeys" class="top-menu">
          <a-menu-item v-for="item in menuItems" :key="item.key" @click="navigate(item)">
            <component :is="item.icon" />
            <span>{{ item.label }}</span>
          </a-menu-item>
        </a-menu>

        <div class="header-actions">
          <template v-if="authStore.isAuthenticated">
            <a-space>
              <a-tag color="blue">{{ authStore.user?.role || 'reader' }}</a-tag>
              <span class="welcome">{{ authStore.user?.username }}</span>
              <a-button @click="logout">退出</a-button>
            </a-space>
          </template>
          <template v-else>
            <a-button type="primary" @click="$router.push('/login')">登录 / 注册</a-button>
          </template>
        </div>
      </div>
    </a-layout-header>

    <a-layout-content>
      <router-view />
    </a-layout-content>
  </a-layout>
</template>

<style scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  height: auto;
  line-height: normal;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid #eef2f7;
  padding: 0 24px;
}

.header-inner {
  display: flex;
  align-items: center;
  gap: 20px;
  min-height: 72px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  min-width: 240px;
}

.brand-badge {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: linear-gradient(135deg, #2563eb, #7c3aed);
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 800;
}

.brand-title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.brand-subtitle {
  font-size: 12px;
  color: #6b7280;
}

.top-menu {
  flex: 1;
  min-width: 0;
  border-bottom: none;
  background: transparent;
}

.header-actions {
  white-space: nowrap;
}

.welcome {
  color: #374151;
}

@media (max-width: 980px) {
  .header {
    padding: 0 12px;
  }

  .header-inner {
    flex-wrap: wrap;
    padding: 12px 0;
  }

  .brand {
    min-width: auto;
  }

  .top-menu {
    order: 3;
    width: 100%;
  }
}
</style>

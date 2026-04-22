import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../layouts/AppLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import ArticleDetailView from '../views/ArticleDetailView.vue'
import EditorView from '../views/EditorView.vue'
import ProfileView from '../views/ProfileView.vue'
import DashboardView from '../views/DashboardView.vue'
import AIAssistantView from '../views/AIAssistantView.vue'
import ManageView from '../views/ManageView.vue'
import ModerationView from '../views/ModerationView.vue'
import NotFoundView from '../views/NotFoundView.vue'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: AppLayout,
      children: [
        { path: '', name: 'home', component: HomeView },
        { path: 'articles/:slug', name: 'article-detail', component: ArticleDetailView },
        {
          path: 'editor',
          name: 'editor',
          component: EditorView,
          meta: { requiresAuth: true, roles: ['admin', 'author'] },
        },
        {
          path: 'profile',
          name: 'profile',
          component: ProfileView,
          meta: { requiresAuth: true },
        },
        {
          path: 'dashboard',
          name: 'dashboard',
          component: DashboardView,
          meta: { requiresAuth: true, roles: ['admin', 'author'] },
        },
        {
          path: 'manage',
          name: 'manage',
          component: ManageView,
          meta: { requiresAuth: true, roles: ['admin', 'author'] },
        },
        {
          path: 'moderation',
          name: 'moderation',
          component: ModerationView,
          meta: { requiresAuth: true, roles: ['admin', 'author'] },
        },
        {
          path: 'ai',
          name: 'ai',
          component: AIAssistantView,
          meta: { requiresAuth: true },
        },
      ],
    },
    { path: '/login', name: 'login', component: LoginView },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  const authStore = useAuthStore()
  authStore.hydrate()

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.name === 'login' && authStore.isAuthenticated) {
    return { name: 'home' }
  }

  const roles = to.meta.roles || []
  if (roles.length && !roles.includes(authStore.user?.role)) {
    return { name: 'home' }
  }

  return true
})

export default router

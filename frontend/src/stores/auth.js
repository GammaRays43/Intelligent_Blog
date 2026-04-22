import { defineStore } from 'pinia'
import { message } from 'ant-design-vue'
import request from '../utils/request'

const TOKEN_KEY = 'smart-blog-access-token'
const REFRESH_KEY = 'smart-blog-refresh-token'
const USER_KEY = 'smart-blog-user'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    accessToken: '',
    refreshToken: '',
    user: null,
    hydrated: false,
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.accessToken),
    isManager: (state) => ['admin', 'author'].includes(state.user?.role),
  },
  actions: {
    hydrate() {
      if (this.hydrated) return
      this.accessToken = localStorage.getItem(TOKEN_KEY) || ''
      this.refreshToken = localStorage.getItem(REFRESH_KEY) || ''
      this.user = JSON.parse(localStorage.getItem(USER_KEY) || 'null')
      this.hydrated = true
    },
    persist() {
      localStorage.setItem(TOKEN_KEY, this.accessToken || '')
      localStorage.setItem(REFRESH_KEY, this.refreshToken || '')
      localStorage.setItem(USER_KEY, JSON.stringify(this.user || null))
    },
    clear() {
      this.accessToken = ''
      this.refreshToken = ''
      this.user = null
      this.persist()
    },
    async login(payload) {
      // #region debug-point B:auth-login-request
      fetch('http://127.0.0.1:7777/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sessionId:'auth-register-login-no-response',runId:'pre-fix',hypothesisId:'B',location:'frontend/src/stores/auth.js:login',msg:'[DEBUG] authStore.login request start',data:{username:payload?.username},ts:Date.now()})}).catch(()=>{})
      // #endregion
      const { data } = await request.post('/api/auth/login/', payload)
      // #region debug-point C:auth-login-success
      fetch('http://127.0.0.1:7777/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sessionId:'auth-register-login-no-response',runId:'pre-fix',hypothesisId:'C',location:'frontend/src/stores/auth.js:login:success',msg:'[DEBUG] authStore.login success',data:{userId:data?.user?.id,role:data?.user?.role,hasAccess:Boolean(data?.tokens?.access)},ts:Date.now()})}).catch(()=>{})
      // #endregion
      this.accessToken = data.tokens.access
      this.refreshToken = data.tokens.refresh
      this.user = data.user
      this.persist()
      message.success('登录成功')
      return data
    },
    async register(payload) {
      // #region debug-point B:auth-register-request
      fetch('http://127.0.0.1:7777/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sessionId:'auth-register-login-no-response',runId:'pre-fix',hypothesisId:'B',location:'frontend/src/stores/auth.js:register',msg:'[DEBUG] authStore.register request start',data:{username:payload?.username,email:payload?.email},ts:Date.now()})}).catch(()=>{})
      // #endregion
      const { data } = await request.post('/api/auth/register/', payload)
      // #region debug-point C:auth-register-success
      fetch('http://127.0.0.1:7777/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sessionId:'auth-register-login-no-response',runId:'pre-fix',hypothesisId:'C',location:'frontend/src/stores/auth.js:register:success',msg:'[DEBUG] authStore.register success',data:{userId:data?.user?.id,role:data?.user?.role,hasAccess:Boolean(data?.tokens?.access)},ts:Date.now()})}).catch(()=>{})
      // #endregion
      this.accessToken = data.tokens.access
      this.refreshToken = data.tokens.refresh
      this.user = data.user
      this.persist()
      message.success('注册成功')
      return data
    },
    async fetchProfile() {
      const { data } = await request.get('/api/auth/me/')
      this.user = data
      this.persist()
      return data
    },
    async updateProfile(payload) {
      const { data } = await request.patch('/api/auth/me/', payload)
      this.user = data.user
      this.persist()
      message.success('资料已更新')
      return data
    },
    logout() {
      this.clear()
      message.success('已退出登录')
    },
  },
})

import axios from 'axios'

function extractErrorMessage(payload) {
  if (!payload) return ''
  if (typeof payload === 'string') return payload
  if (Array.isArray(payload)) return payload.map(extractErrorMessage).filter(Boolean).join('；')

  if (payload.detail) return extractErrorMessage(payload.detail)
  if (payload.message) return extractErrorMessage(payload.message)
  if (payload.non_field_errors) return extractErrorMessage(payload.non_field_errors)

  const fieldMessages = Object.entries(payload)
    .map(([field, value]) => {
      const text = extractErrorMessage(value)
      return text ? `${field}: ${text}` : ''
    })
    .filter(Boolean)

  return fieldMessages.join('；')
}

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/',
  timeout: 30000,
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('smart-blog-access-token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => response,
  (error) => {
    const parsedMessage = extractErrorMessage(error.response?.data)
    if (parsedMessage) {
      return Promise.reject(new Error(parsedMessage))
    }
    if (!error.response) {
      return Promise.reject(new Error('网络异常或后端服务未启动，请稍后重试。'))
    }
    if (error.response.status >= 500) {
      return Promise.reject(new Error('服务器内部错误，请稍后重试。'))
    }
    return Promise.reject(new Error(error.message || '请求失败'))
  },
)

export default request

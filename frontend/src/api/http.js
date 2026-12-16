import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const http = axios.create({
  // 默认走 Vite 代理；部署到不同源后端时可用 VITE_API_BASE 覆盖
  baseURL: import.meta.env.VITE_API_BASE || '/api/v1',
  timeout: 30000,
})

let unauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

// 自动携带 Bearer 令牌
http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    const url = error.config?.url || ''
    const isLoginRequest = url.includes('/auth/login')

    // 登录失败由登录页自行提示，避免与全局提示重复
    if (isLoginRequest) {
      return Promise.reject(error)
    }

    if (status === 401) {
      const auth = useAuthStore()
      auth.logout()
      if (unauthorizedHandler) unauthorizedHandler()
      ElMessage.warning('登录状态已失效，请重新登录')
    } else if (status === 403) {
      ElMessage.error(typeof detail === 'string' ? detail : '当前角色无权执行该操作')
    } else if (typeof detail === 'string') {
      ElMessage.error(detail)
    } else if (Array.isArray(detail)) {
      ElMessage.error('请求参数有误')
    } else {
      ElMessage.error(error.message || '网络异常，请稍后重试')
    }

    return Promise.reject(error)
  }
)

export default http

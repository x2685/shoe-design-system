import http from './http'

// 登录：POST /api/v1/auth/login
export function login(payload) {
  return http.post('/auth/login', payload).then((response) => response.data)
}

// 注册：POST /api/v1/auth/register
export function register(payload) {
  return http.post('/auth/register', payload).then((response) => response.data)
}

// 获取当前用户（可用于校验令牌）
export function fetchProfile() {
  return http.get('/auth/me').then((response) => response.data)
}

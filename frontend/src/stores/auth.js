import { defineStore } from 'pinia'

const TOKEN_KEY = 'shoe_token'
const USER_KEY = 'shoe_user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: readUser(),
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    displayName: (state) => state.user?.display_name || state.user?.username || '未知用户',
    roleLabel: (state) => state.user?.role_label || '未分配角色',
    // 项目模块仅对设计师与管理员开放，和后端保持一致
    canUseProjects: (state) => ['designer', 'admin'].includes(state.user?.role),
    // BOM 核算仅对工厂版师与管理员开放，和后端保持一致
    canUseBom: (state) => ['pattern_maker', 'admin'].includes(state.user?.role),
    // 车间工单仅对工厂版师与管理员开放，和后端保持一致
    canUseWorkOrders: (state) => ['pattern_maker', 'admin'].includes(state.user?.role),
  },
  actions: {
    setSession(payload) {
      this.token = payload.access_token
      this.user = payload.user
      localStorage.setItem(TOKEN_KEY, payload.access_token)
      localStorage.setItem(USER_KEY, JSON.stringify(payload.user))
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
  },
})

import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
    meta: { public: true },
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/RegisterView.vue'),
    meta: { public: true },
  },
  {
    path: '/projects',
    name: 'projects',
    component: () => import('../views/ProjectsView.vue'),
    meta: { module: 'projects' },
  },
  {
    path: '/materials',
    name: 'materials',
    component: () => import('../views/MaterialsLibraryView.vue'),
  },
  {
    path: '/bom',
    name: 'bom',
    component: () => import('../views/BomCalculatorView.vue'),
    meta: { module: 'bom' },
  },
  {
    path: '/work-orders',
    name: 'work-orders',
    component: () => import('../views/WorkOrdersView.vue'),
    meta: { module: 'work-orders' },
  },
  {
    path: '/projects/:id',
    name: 'project-workbench',
    component: () => import('../views/DesignerWorkbenchView.vue'),
    props: true,
    meta: { module: 'projects' },
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('../views/ForbiddenView.vue'),
    meta: { public: true },
  },
  {
    path: '/404',
    name: 'not-found-page',
    component: () => import('../views/NotFoundView.vue'),
    meta: { public: true },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('../views/NotFoundView.vue'),
    meta: { public: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 角色无权访问某模块时展示 403 页面，并在 query 中携带被拒绝的路径
function canAccessModule(auth, moduleName) {
  if (moduleName === 'projects') return auth.canUseProjects
  if (moduleName === 'bom') return auth.canUseBom
  if (moduleName === 'work-orders') return auth.canUseWorkOrders
  return true
}

router.beforeEach((to) => {
  const auth = useAuthStore()

  // 已登录访问登录 / 注册页时回到业务首页
  if ((to.path === '/login' || to.path === '/register') && auth.isLoggedIn) {
    return { path: auth.canUseProjects ? '/projects' : '/materials' }
  }

  // 公开页面（首页、登录、注册、403、404）直接放行
  if (to.meta.public) return true

  // 未登录访问业务页面时跳转登录
  if (!auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  // 已登录但角色无权使用该模块：跳转 403 并携带来源路径，不再静默重定向
  if (to.meta.module && !canAccessModule(auth, to.meta.module)) {
    return { name: 'forbidden', query: { from: to.fullPath } }
  }

  return true
})

export default router

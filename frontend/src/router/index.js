import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import LoginView from '../views/LoginView.vue'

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
    component: LoginView,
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
  },
  {
    path: '/work-orders',
    name: 'work-orders',
    component: () => import('../views/WorkOrdersView.vue'),
  },
  {
    path: '/projects/:id',
    name: 'project-workbench',
    component: () => import('../views/DesignerWorkbenchView.vue'),
    props: true,
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 未登录访问业务页面时跳转登录，已登录访问登录页时回到首页
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if ((to.path === '/login' || to.path === '/register') && auth.isLoggedIn) {
    return { path: auth.canUseProjects ? '/projects' : '/materials' }
  }
  // 工厂版师无项目模块权限，统一引导到素材库
  if (to.path.startsWith('/projects') && !auth.canUseProjects) {
    return { path: '/materials' }
  }
  // BOM 核算仅对工厂版师与管理员开放
  if (to.path.startsWith('/bom') && !auth.canUseBom) {
    return { path: auth.canUseProjects ? '/projects' : '/materials' }
  }
  // 车间工单仅对工厂版师与管理员开放
  if (to.path.startsWith('/work-orders') && !auth.canUseWorkOrders) {
    return { path: auth.canUseProjects ? '/projects' : '/materials' }
  }
  return true
})

export default router

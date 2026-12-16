<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="header-inner">
        <div class="header-brand" @click="goHome">
          <span class="brand-mark small">鞋</span>
          <div>
            <p class="brand-name">鞋绘智搭</p>
            <p class="brand-sub mono">SHOE DESIGN SYSTEM</p>
          </div>
        </div>

        <nav class="header-nav" aria-label="主导航">
          <button
            v-if="auth.canUseProjects"
            class="nav-item mono"
            :class="{ active: isProjects }"
            type="button"
            @click="goHome"
          >
            PROJECTS
          </button>
          <button
            v-if="auth.canUseBom"
            class="nav-item mono"
            :class="{ active: isBom }"
            type="button"
            @click="goBom"
          >
            BOM
          </button>
          <button
            v-if="auth.canUseWorkOrders"
            class="nav-item mono"
            :class="{ active: isOrders }"
            type="button"
            @click="goOrders"
          >
            ORDERS
          </button>
          <button
            class="nav-item mono"
            :class="{ active: isMaterials }"
            type="button"
            @click="goMaterials"
          >
            MATERIALS
          </button>
        </nav>

        <div class="header-user">
          <div class="user-copy">
            <span class="user-name">{{ auth.displayName }}</span>
            <span class="user-role mono">{{ auth.roleLabel }}</span>
          </div>
          <el-button class="logout-btn" :icon="SwitchButton" text @click="handleLogout">
            退出
          </el-button>
        </div>
      </div>
    </header>

    <main class="app-main" :class="{ fluid }">
      <slot />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { SwitchButton } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'

defineProps({
  // 工作台等全宽页面使用 fluid，取消内容最大宽度与内边距
  fluid: { type: Boolean, default: false },
})

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const isProjects = computed(() => route.path.startsWith('/projects'))
const isMaterials = computed(() => route.path.startsWith('/materials'))
const isBom = computed(() => route.path.startsWith('/bom'))
const isOrders = computed(() => route.path.startsWith('/work-orders'))

function goHome() {
  router.push(auth.canUseProjects ? '/projects' : '/materials')
}

function goBom() {
  router.push('/bom')
}

function goOrders() {
  router.push('/work-orders')
}

function goMaterials() {
  router.push('/materials')
}

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确认退出当前账号？', '退出登录', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  auth.logout()
  router.replace('/login')
}
</script>

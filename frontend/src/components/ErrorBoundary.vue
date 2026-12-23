<template>
  <slot v-if="!hasError" />
  <div v-else class="boundary-page" role="alert">
    <section class="boundary-card">
      <p class="eyebrow mono">RUNTIME / ERROR BOUNDARY</p>
      <p class="boundary-code mono" aria-hidden="true">ERROR</p>
      <h1>页面出现异常</h1>
      <p class="boundary-desc">
        页面在渲染过程中发生了未预期的错误，已由全局错误边界捕获，避免整页空白。
        你可以重新加载当前页面，或返回首页继续使用其他功能。
      </p>
      <p class="boundary-path mono">
        <b>ROUTE</b>
        <span>{{ currentPath }}</span>
      </p>
      <div class="boundary-actions">
        <el-button type="primary" :icon="RefreshRight" @click="reload">重新加载</el-button>
        <el-button :icon="HomeFilled" @click="goHome">返回首页</el-button>
      </div>
      <p class="boundary-foot mono">错误详情已输出到浏览器控制台，便于排查</p>
    </section>
  </div>
</template>

<script setup>
import { computed, onErrorCaptured, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { HomeFilled, RefreshRight } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const hasError = ref(false)
const currentPath = computed(() => route.fullPath || '/')

onErrorCaptured((error, _instance, info) => {
  // 仅向控制台输出错误详情，兜底界面不展示可能含敏感数据的异常信息
  console.error('[ErrorBoundary] 页面渲染异常：', error, info)
  hasError.value = true
  return false
})

// 切换到其他路由后自动恢复，重新渲染新的页面
watch(
  () => route.fullPath,
  () => {
    hasError.value = false
  }
)

function reload() {
  window.location.reload()
}

function goHome() {
  const path = auth.isLoggedIn ? (auth.canUseProjects ? '/projects' : '/materials') : '/'
  hasError.value = false
  if (route.path === path) {
    window.location.reload()
  } else {
    router.push(path)
  }
}
</script>

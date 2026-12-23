<template>
  <AppShell>
    <section class="err-page">
      <article class="err-card">
        <p class="eyebrow mono">ERROR / 404 NOT FOUND</p>
        <p class="err-code mono" aria-hidden="true">4<span>0</span>4</p>
        <h1>页面不存在</h1>
        <p class="err-desc">
          你访问的地址可能已失效、被移动或从未存在。请检查链接是否正确，
          或返回首页继续使用其他功能。
        </p>
        <p class="err-path mono">
          <b>PATH</b>
          <span>{{ currentPath }}</span>
        </p>
        <div class="err-actions">
          <el-button type="primary" :icon="HomeFilled" @click="goHome">返回首页</el-button>
          <el-button :icon="Back" @click="goBack">返回上一页</el-button>
        </div>
        <p class="err-foot">ROUTE NOT MATCHED · SHOE DESIGN SYSTEM</p>
      </article>
    </section>
  </AppShell>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Back, HomeFilled } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const currentPath = computed(() => route.fullPath || '/')

function homePath() {
  if (!auth.isLoggedIn) return '/'
  return auth.canUseProjects ? '/projects' : '/materials'
}

function goHome() {
  router.replace(homePath())
}

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.replace(homePath())
  }
}
</script>

<template>
  <AppShell>
    <section class="err-page">
      <article class="err-card">
        <p class="eyebrow mono">ERROR / 403 FORBIDDEN</p>
        <p class="err-code mono" aria-hidden="true">4<span>0</span>3</p>
        <h1>当前账号无权访问该页面</h1>
        <p class="err-desc">
          你当前登录的角色为「{{ auth.roleLabel }}」，该角色没有访问此模块的权限。
          如确需使用，请联系管理员调整角色，或切换其他账号后重试。
        </p>
        <p v-if="fromPath" class="err-path mono">
          <b>FROM</b>
          <span>{{ fromPath }}</span>
        </p>
        <div class="err-actions">
          <el-button type="primary" :icon="HomeFilled" @click="goHome">返回首页</el-button>
          <el-button :icon="Back" @click="goBack">返回上一页</el-button>
          <el-button text @click="switchAccount">切换账号</el-button>
        </div>
        <p class="err-foot">ACCESS DENIED · ROLE / {{ auth.roleLabel }}</p>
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

// 只展示站内相对路径，避免把外部地址或异常内容带到页面上
const fromPath = computed(() => {
  const raw = route.query.from
  if (typeof raw !== 'string' || !raw.startsWith('/') || raw.startsWith('//')) return ''
  return raw
})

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

function switchAccount() {
  auth.logout()
  router.replace('/login')
}
</script>

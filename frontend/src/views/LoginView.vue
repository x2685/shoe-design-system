<template>
  <div class="login-page">
    <aside class="login-brand grid-surface-dark">
      <div class="brand-top">
        <span class="brand-mark">鞋</span>
        <div>
          <p class="brand-name">鞋绘智搭</p>
          <p class="brand-sub mono">SHOE DESIGN SYSTEM</p>
        </div>
      </div>

      <div class="brand-copy">
        <p class="eyebrow mono">DESIGN · ENGINEERING · PRODUCTION</p>
        <h1>从灵感<br />到<span class="accent">可制造</span>的鞋面。</h1>
        <p class="brand-desc">
          鞋面线稿生成、工艺解析、BOM 核算与车间工单，
          一套面向鞋履研发的轻量协作系统。
        </p>
        <ul class="brand-points mono">
          <li><span>01</span> AI 鞋面生成</li>
          <li><span>02</span> 工艺解析 / 裁片坐标</li>
          <li><span>03</span> BOM 与工单闭环</li>
        </ul>
      </div>

      <div class="brand-footer mono">
        <span>SYS.VERSION 0.5.0</span>
        <span>API /api/v1</span>
      </div>
    </aside>

    <main class="login-panel">
      <div class="login-card">
        <p class="eyebrow mono">ACCESS / SIGN IN</p>
        <h2>账号登录</h2>
        <p class="login-hint">
          项目空间对设计师与管理员开放；工厂版师可使用解析、BOM 与工单接口。
        </p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent
        >
          <el-form-item label="账号" prop="username">
            <el-input
              v-model="form.username"
              size="large"
              placeholder="请输入用户名"
              :prefix-icon="User"
              autocomplete="username"
              @keyup.enter="submit"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="请输入密码"
              :prefix-icon="Lock"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>

          <el-button
            class="login-submit"
            type="primary"
            size="large"
            :loading="submitting"
            @click="submit"
          >
            进入系统
            <el-icon class="submit-arrow"><Right /></el-icon>
          </el-button>

          <div class="auth-switch">
            <span>还没有账号？</span>
            <button type="button" class="auth-link" @click="router.push('/register')">
              注册设计师 / 工厂版师
            </button>
          </div>
        </el-form>

        <div class="login-foot mono">
          <span>ROLE / DESIGNER · PATTERN MAKER · ADMIN</span>
          <span>首个注册账号自动成为管理员</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Right, User } from '@element-plus/icons-vue'
import { login } from '../api/auth'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const formRef = ref()
const submitting = ref(false)
const form = reactive({
  username: typeof route.query.username === 'string' ? route.query.username : '',
  password: '',
})
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function submit() {
  if (submitting.value) return

  try {
    await formRef.value.validate()
  } catch {
    return
  }

  submitting.value = true
  try {
    const data = await login({
      username: form.username.trim(),
      password: form.password,
    })
    auth.setSession(data)

    const fallbackPath = auth.canUseProjects ? '/projects' : '/materials'
    if (auth.canUseProjects) {
      ElMessage.success(`欢迎回来，${auth.displayName}`)
    } else {
      ElMessage.info('登录成功：已进入素材库')
    }

    const rawRedirect = route.query.redirect
    // 仅允许站内相对路径，避免被 redirect 参数带到外部地址
    const validRedirect =
      typeof rawRedirect === 'string' &&
      rawRedirect.startsWith('/') &&
      !rawRedirect.startsWith('//')
    let redirect = validRedirect ? rawRedirect : fallbackPath
    // 工厂版师不允许进入项目模块
    if (!auth.canUseProjects && redirect.startsWith('/projects')) {
      redirect = '/materials'
    }
    router.replace(redirect)
  } catch (error) {
    const detail = error.response?.data?.detail
    ElMessage.error(typeof detail === 'string' ? detail : '登录失败，请检查账号密码')
  } finally {
    submitting.value = false
  }
}
</script>

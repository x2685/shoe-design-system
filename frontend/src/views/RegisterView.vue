<template>
  <div class="login-page register-page">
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
        <h1>加入鞋履<br /><span class="accent">研发协作</span>。</h1>
        <p class="brand-desc">
          设计师负责鞋面与项目，工厂版师负责 BOM 与工单，
          管理员负责整体权限与协同。
        </p>
        <ul class="brand-points mono">
          <li><span>01</span> 设计师 / 工厂版师自助注册</li>
          <li><span>02</span> 首个账号自动成为管理员</li>
          <li><span>03</span> 按角色开放对应业务模块</li>
        </ul>
      </div>

      <div class="brand-footer mono">
        <span>SYS.VERSION 0.5.0</span>
        <span>API /api/v1</span>
      </div>
    </aside>

    <main class="login-panel">
      <div class="login-card register-card">
        <p class="eyebrow mono">ACCESS / REGISTER</p>
        <h2>创建账号</h2>
        <p class="login-hint">
          注册设计师或工厂版师账号。系统首个注册账号会自动成为管理员。
        </p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          class="register-form"
          @submit.prevent
        >
          <el-form-item label="账号" prop="username">
            <el-input
              v-model="form.username"
              size="large"
              placeholder="3~32 位字母 / 数字 / 下划线"
              :prefix-icon="User"
              autocomplete="username"
            />
          </el-form-item>

          <el-form-item label="显示名称" prop="display_name">
            <el-input
              v-model="form.display_name"
              size="large"
              placeholder="可选，默认使用账号"
              :prefix-icon="User"
              autocomplete="nickname"
            />
          </el-form-item>

          <el-form-item label="角色" prop="role">
            <el-select v-model="form.role" size="large" style="width: 100%">
              <el-option
                v-for="option in roleOptions"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="至少 6 位"
              :prefix-icon="Lock"
              autocomplete="new-password"
            />
          </el-form-item>

          <el-form-item label="确认密码" prop="confirmPassword">
            <el-input
              v-model="form.confirmPassword"
              size="large"
              type="password"
              show-password
              placeholder="请再次输入密码"
              :prefix-icon="Lock"
              autocomplete="new-password"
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
            创建账号
            <el-icon class="submit-arrow"><Right /></el-icon>
          </el-button>
        </el-form>

        <div class="auth-switch">
          <span>已有账号？</span>
          <button type="button" class="auth-link" @click="router.push('/login')">
            返回登录
          </button>
        </div>

        <div class="login-foot mono">
          <span>ROLE / DESIGNER · PATTERN MAKER</span>
          <span>首个注册账号自动成为管理员</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Right, User } from '@element-plus/icons-vue'
import { register } from '../api/auth'

const router = useRouter()
const formRef = ref()
const submitting = ref(false)

const roleOptions = [
  { label: '设计师', value: 'designer' },
  { label: '工厂版师', value: 'pattern_maker' },
]
const roleLabels = {
  designer: '设计师',
  pattern_maker: '工厂版师',
  admin: '管理员',
}

const form = reactive({
  username: '',
  display_name: '',
  role: 'designer',
  password: '',
  confirmPassword: '',
})

const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    {
      pattern: /^[A-Za-z0-9_]{3,32}$/,
      message: '账号需为 3~32 位字母、数字或下划线',
      trigger: 'blur',
    },
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度需在 6~64 位之间', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== form.password) {
          callback(new Error('两次输入的密码不一致'))
          return
        }
        callback()
      },
      trigger: 'blur',
    },
  ],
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
    const user = await register({
      username: form.username.trim().toLowerCase(),
      password: form.password,
      role: form.role,
      display_name: form.display_name.trim(),
    })
    const roleLabel = roleLabels[user.role] || user.role
    ElMessage.success(`注册成功：${roleLabel}，请登录`)
    router.replace({ path: '/login', query: { username: user.username } })
  } catch {
    // 错误提示由 http 拦截器统一处理（用户名已存在、管理员权限等）
  } finally {
    submitting.value = false
  }
}
</script>

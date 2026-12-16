<template>
  <AppShell>
    <section class="page-head">
      <div class="page-head-copy">
        <p class="eyebrow mono">PROJECT / INDEX</p>
        <h1>项目列表</h1>
        <p class="page-meta mono">
          TOTAL {{ String(total).padStart(2, '0') }} · PAGE {{ String(page).padStart(2, '0') }}
        </p>
      </div>

      <div class="page-head-actions">
        <el-input
          v-model="keyword"
          class="search-input"
          placeholder="按项目名称检索"
          clearable
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-button :icon="Refresh" @click="handleSearch">刷新</el-button>
        <el-button type="primary" :icon="Plus" @click="dialogVisible = true">
          新建项目
        </el-button>
      </div>
    </section>

    <div v-if="forbidden" class="state-panel">
      <p class="state-code mono">403 / FORBIDDEN</p>
      <h2>当前角色无权访问项目管理</h2>
      <p>项目模块仅对设计师与管理员开放。如需访问，请联系管理员调整角色。</p>
      <el-button type="primary" plain @click="handleLogout">切换账号</el-button>
    </div>

    <template v-else>
      <div
        v-loading="loading"
        class="project-grid"
        element-loading-background="rgba(242, 243, 245, 0.72)"
      >
        <article
          v-for="(project, index) in projects"
          :key="project.id"
          class="project-card"
          role="button"
          tabindex="0"
          @click="openProject(project)"
          @keyup.enter="openProject(project)"
        >
          <div class="project-cover">
            <img
              v-if="project.cover_image"
              :src="project.cover_image"
              :alt="project.name"
            />
            <div v-else class="cover-placeholder grid-surface-dark">
              <span class="cover-index mono">{{ padId(project.id) }}</span>
              <span class="cover-label mono">
                NO COVER / {{ String(index + 1).padStart(2, '0') }}
              </span>
            </div>
            <span class="project-status mono">ACTIVE</span>
          </div>

          <div class="project-body">
            <div class="project-title-row">
              <h3>{{ project.name }}</h3>
              <span class="project-id mono">{{ padId(project.id) }}</span>
            </div>
            <p class="project-desc">{{ project.description || '暂无项目描述' }}</p>
            <div class="project-meta mono">
              <span>UPDATED</span>
              <span>{{ formatDateTime(project.updated_at) }}</span>
            </div>
          </div>

          <div class="project-foot">
            <span class="mono">OPEN WORKSPACE</span>
            <span class="open-arrow">→</span>
          </div>
        </article>

        <div v-if="!loading && projects.length === 0" class="empty-card grid-surface">
          <p class="state-code mono">EMPTY / 000</p>
          <h3>还没有项目</h3>
          <p>创建第一个项目，开始鞋面设计与工艺协作。</p>
          <el-button type="primary" :icon="Plus" @click="dialogVisible = true">
            新建项目
          </el-button>
        </div>
      </div>

      <div v-if="total > pageSize" class="pager-row">
        <el-pagination
          background
          layout="prev, pager, next"
          :current-page="page"
          :page-size="pageSize"
          :total="total"
          @current-change="handlePageChange"
        />
      </div>
    </template>

    <el-dialog
      v-model="dialogVisible"
      class="industrial-dialog"
      title="新建项目"
      width="480px"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        :rules="createRules"
        label-position="top"
        @submit.prevent
      >
        <el-form-item label="项目名称" prop="name">
          <el-input
            v-model="createForm.name"
            maxlength="120"
            show-word-limit
            placeholder="例如：春季网布跑鞋"
          />
        </el-form-item>
        <el-form-item label="项目描述" prop="description">
          <el-input
            v-model="createForm.description"
            type="textarea"
            :rows="4"
            maxlength="2000"
            show-word-limit
            placeholder="填写设计目标、使用场景或备注"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">
          创建项目
        </el-button>
      </template>
    </el-dialog>
  </AppShell>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import { createProject, fetchProjects } from '../api/projects'
import { useAuthStore } from '../stores/auth'
import { formatDateTime, padId } from '../utils/format'

const router = useRouter()
const auth = useAuthStore()

const loading = ref(false)
const forbidden = ref(false)
const projects = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(9)
const keyword = ref('')

const dialogVisible = ref(false)
const creating = ref(false)
const createFormRef = ref()
const createForm = reactive({ name: '', description: '' })
const createRules = {
  name: [
    { required: true, message: '请输入项目名称', trigger: 'blur' },
    { min: 1, max: 120, message: '名称长度需在 1~120 字之间', trigger: 'blur' },
  ],
}

async function loadProjects() {
  loading.value = true
  try {
    const data = await fetchProjects({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value.trim() || undefined,
    })
    projects.value = data.items || []
    total.value = data.total || 0
    forbidden.value = false
  } catch (error) {
    if (error.response?.status === 403) {
      forbidden.value = true
      projects.value = []
      total.value = 0
    }
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadProjects()
}

function handlePageChange(nextPage) {
  page.value = nextPage
  loadProjects()
}

function resetForm() {
  createForm.name = ''
  createForm.description = ''
  createFormRef.value?.clearValidate()
}

async function submitCreate() {
  try {
    await createFormRef.value.validate()
  } catch {
    return
  }

  creating.value = true
  try {
    await createProject({
      name: createForm.name.trim(),
      description: createForm.description.trim(),
    })
    ElMessage.success('项目已创建')
    dialogVisible.value = false
    page.value = 1
    await loadProjects()
  } finally {
    creating.value = false
  }
}

function openProject(project) {
  router.push({ name: 'project-workbench', params: { id: project.id } })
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

onMounted(loadProjects)
</script>

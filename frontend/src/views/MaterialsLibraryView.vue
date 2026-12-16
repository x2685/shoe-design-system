<template>
  <AppShell>
    <section class="page-head">
      <div class="page-head-copy">
        <p class="eyebrow mono">MATERIAL / LIBRARY</p>
        <h1>素材库</h1>
        <p class="page-meta mono">
          TOTAL {{ String(total).padStart(2, '0') }} · TAGS {{ String(tags.length).padStart(2, '0') }}
        </p>
      </div>

      <div class="page-head-actions">
        <el-input
          v-model="keyword"
          class="search-input"
          placeholder="关键词检索：名称 / 标签 / 描述"
          clearable
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-button :icon="Refresh" @click="handleSearch">刷新</el-button>
        <el-button type="primary" :icon="Plus" @click="openUpload">上传素材</el-button>
      </div>
    </section>

    <div class="tag-bar">
      <button
        type="button"
        class="tag-filter"
        :class="{ active: !activeTag }"
        @click="selectTag('')"
      >
        全部
      </button>
      <button
        v-for="tag in tags.slice(0, 16)"
        :key="tag"
        type="button"
        class="tag-filter"
        :class="{ active: activeTag === tag }"
        @click="selectTag(tag)"
      >
        #{{ tag }}
      </button>
    </div>

    <div
      v-loading="loading"
      class="material-grid"
      element-loading-background="rgba(242, 243, 245, 0.72)"
    >
      <article v-for="material in materials" :key="material.id" class="material-card">
        <div class="material-cover" @click="openPreview(material)">
          <img :src="material.image_url" :alt="material.name" loading="lazy" />
          <span class="material-size mono">{{ material.width }}×{{ material.height }}</span>
          <span v-if="material.category" class="material-category mono">
            {{ material.category }}
          </span>
        </div>

        <div class="material-body">
          <h3>{{ material.name }}</h3>
          <div class="material-tags">
            <button
              v-for="tag in material.tags.slice(0, 5)"
              :key="tag"
              type="button"
              class="material-tag"
              @click="selectTag(tag)"
            >
              #{{ tag }}
            </button>
            <span v-if="!material.tags.length" class="muted">无标签</span>
          </div>
          <p class="material-desc">{{ material.description || '暂无描述' }}</p>
          <div class="material-meta mono">
            <span>{{ formatDateTime(material.created_at) }}</span>
            <span>{{ formatFileSize(material.file_size) }}</span>
          </div>
        </div>

        <div class="material-actions">
          <el-button size="small" text @click="openPreview(material)">预览</el-button>
          <el-button size="small" text @click="openTagEditor(material)">编辑标签</el-button>
          <el-button
            size="small"
            type="primary"
            plain
            :disabled="!auth.canUseProjects"
            :title="auth.canUseProjects ? '' : '工厂版师账号无项目权限'"
            @click="openProjectPicker(material)"
          >
            作为参考图
          </el-button>
        </div>
      </article>

      <div v-if="!loading && materials.length === 0" class="material-empty grid-surface">
        <p class="state-code mono">LIBRARY / EMPTY</p>
        <h3>还没有素材</h3>
        <p>上传鞋样图片，系统会自动生成标签并纳入检索。</p>
        <el-button type="primary" :icon="Plus" @click="openUpload">上传素材</el-button>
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

    <!-- 上传素材 -->
    <el-dialog
      v-model="uploadVisible"
      class="industrial-dialog"
      title="上传鞋样素材"
      width="620px"
      :close-on-click-modal="false"
      @closed="resetUpload"
    >
      <div class="upload-layout">
        <div>
          <input
            ref="fileInputRef"
            type="file"
            accept="image/*"
            hidden
            @change="onUploadFileChange"
          />
          <button class="upload-dropzone" type="button" @click="fileInputRef?.click()">
            <img v-if="uploadPreview" :src="uploadPreview" alt="素材预览" />
            <template v-else>
              <span class="mono upload-eyebrow">UPLOAD / IMAGE</span>
              <span>点击选择鞋样图片</span>
              <span class="muted mono">JPG / PNG，最大 15MB</span>
            </template>
          </button>
        </div>

        <el-form :model="uploadForm" label-position="top" class="upload-form">
          <el-form-item label="素材名称">
            <el-input v-model="uploadForm.name" maxlength="120" placeholder="缺省使用文件名" />
          </el-form-item>
          <el-form-item label="分类">
            <el-input v-model="uploadForm.category" maxlength="60" placeholder="如：跑鞋 / 面料 / 鞋面" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input
              v-model="uploadForm.description"
              type="textarea"
              :rows="2"
              maxlength="500"
              placeholder="可选描述"
            />
          </el-form-item>
          <el-form-item label="自动标签">
            <el-switch v-model="uploadForm.autoTag" />
            <span class="inline-hint">上传后自动识别主色 / 背景 / 纹理等标签</span>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!uploadFile" @click="submitUpload">
          上传
        </el-button>
      </template>
    </el-dialog>

    <!-- 标签编辑 -->
    <el-dialog
      v-model="tagEditorVisible"
      class="industrial-dialog"
      title="编辑素材标签"
      width="460px"
      @closed="editingMaterial = null"
    >
      <el-input
        v-model="tagText"
        type="textarea"
        :rows="4"
        placeholder="多个标签用逗号或换行分隔"
      />
      <p class="dialog-hint">标签会覆盖原标签，并立即用于素材检索。</p>
      <template #footer>
        <el-button @click="tagEditorVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingTags" @click="saveTags">保存标签</el-button>
      </template>
    </el-dialog>

    <!-- 素材预览 -->
    <el-dialog
      v-model="previewVisible"
      class="industrial-dialog material-preview"
      title="素材预览"
      width="720px"
    >
      <div v-if="previewMaterial" class="preview-body">
        <img :src="previewMaterial.image_url" :alt="previewMaterial.name" />
        <div class="preview-info">
          <h3>{{ previewMaterial.name }}</h3>
          <p class="mono preview-meta">
            {{ previewMaterial.width }}×{{ previewMaterial.height }} ·
            {{ formatFileSize(previewMaterial.file_size) }} ·
            {{ formatDateTime(previewMaterial.created_at) }}
          </p>
          <div class="material-tags">
            <span v-for="tag in previewMaterial.tags" :key="tag" class="material-tag">
              #{{ tag }}
            </span>
          </div>
          <p v-if="previewMaterial.category" class="preview-category mono">
            CATEGORY / {{ previewMaterial.category }}
          </p>
          <p class="preview-desc">{{ previewMaterial.description || '暂无描述' }}</p>
          <div class="preview-actions">
            <el-button size="small" @click="openTagEditor(previewMaterial)">编辑标签</el-button>
            <el-button
              size="small"
              type="primary"
              :disabled="!auth.canUseProjects"
              @click="openProjectPicker(previewMaterial)"
            >
              作为参考图进入工作台
            </el-button>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 选择目标项目 -->
    <el-dialog
      v-model="projectPickerVisible"
      class="industrial-dialog"
      title="选择目标项目"
      width="480px"
    >
      <div v-if="projectsLoading" class="dialog-loading mono">LOADING PROJECTS…</div>
      <template v-else>
        <p v-if="pickingMaterial" class="dialog-hint">
          将素材「{{ pickingMaterial.name }}」作为参考图载入设计师工作台。
        </p>
        <el-select
          v-if="projects.length"
          v-model="targetProjectId"
          placeholder="选择项目"
          style="width: 100%"
        >
          <el-option
            v-for="project in projects"
            :key="project.id"
            :label="`${padId(project.id)} · ${project.name}`"
            :value="project.id"
          />
        </el-select>
        <div v-else class="dialog-empty">
          <p>暂无可用项目。</p>
          <el-button size="small" type="primary" @click="goProjects">去创建项目</el-button>
        </div>
      </template>

      <template #footer>
        <el-button @click="projectPickerVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!targetProjectId" @click="confirmReference">
          进入工作台
        </el-button>
      </template>
    </el-dialog>
  </AppShell>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import {
  fetchMaterialTags,
  fetchMaterials,
  updateMaterialTags,
  uploadMaterial,
} from '../api/materials'
import { fetchProjects } from '../api/projects'
import { useAuthStore } from '../stores/auth'
import { formatDateTime, formatFileSize, padId } from '../utils/format'
import '../styles/materials.css'

const router = useRouter()
const auth = useAuthStore()

const loading = ref(false)
const materials = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(12)
const keyword = ref('')
const activeTag = ref('')
const tags = ref([])

const uploadVisible = ref(false)
const uploading = ref(false)
const uploadFile = ref(null)
const uploadPreview = ref('')
const fileInputRef = ref(null)
const uploadForm = reactive({
  name: '',
  category: '',
  description: '',
  autoTag: true,
})

const tagEditorVisible = ref(false)
const editingMaterial = ref(null)
const tagText = ref('')
const savingTags = ref(false)

const previewVisible = ref(false)
const previewMaterial = ref(null)

const projectPickerVisible = ref(false)
const projectsLoading = ref(false)
const projects = ref([])
const pickingMaterial = ref(null)
const targetProjectId = ref(null)

async function loadMaterials() {
  loading.value = true
  try {
    const data = await fetchMaterials({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value.trim() || undefined,
      tag: activeTag.value || undefined,
    })
    materials.value = data.items || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

async function loadTags() {
  try {
    tags.value = await fetchMaterialTags()
  } catch {
    tags.value = []
  }
}

function handleSearch() {
  page.value = 1
  loadMaterials()
}

function handlePageChange(nextPage) {
  page.value = nextPage
  loadMaterials()
}

function selectTag(tag) {
  activeTag.value = tag
  page.value = 1
  loadMaterials()
}

function openUpload() {
  resetUpload()
  uploadVisible.value = true
}

function onUploadFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.error('请选择图片文件')
    return
  }
  if (file.size > 15 * 1024 * 1024) {
    ElMessage.error('图片不能超过 15MB')
    return
  }
  if (uploadPreview.value) URL.revokeObjectURL(uploadPreview.value)
  uploadFile.value = file
  uploadPreview.value = URL.createObjectURL(file)
  if (!uploadForm.name.trim()) {
    uploadForm.name = file.name.replace(/\.[^.]+$/, '')
  }
}

function resetUpload() {
  if (uploadPreview.value) URL.revokeObjectURL(uploadPreview.value)
  uploadPreview.value = ''
  uploadFile.value = null
  uploadForm.name = ''
  uploadForm.category = ''
  uploadForm.description = ''
  uploadForm.autoTag = true
}

async function submitUpload() {
  if (!uploadFile.value) {
    ElMessage.warning('请先选择鞋样图片')
    return
  }
  uploading.value = true
  try {
    const material = await uploadMaterial({
      file: uploadFile.value,
      name: uploadForm.name.trim(),
      description: uploadForm.description.trim(),
      category: uploadForm.category.trim(),
      autoTag: uploadForm.autoTag,
    })
    ElMessage.success(`素材已上传，标签：${material.tags.join('、')}`)
    uploadVisible.value = false
    page.value = 1
    await Promise.all([loadMaterials(), loadTags()])
  } catch {
    // 错误提示由 http 拦截器统一处理
  } finally {
    uploading.value = false
  }
}

function openPreview(material) {
  previewMaterial.value = material
  previewVisible.value = true
}

function openTagEditor(material) {
  previewVisible.value = false
  editingMaterial.value = material
  tagText.value = (material.tags || []).join('，')
  tagEditorVisible.value = true
}

async function saveTags() {
  if (!editingMaterial.value) return
  const nextTags = tagText.value
    .split(/[,，\n]/)
    .map((tag) => tag.trim())
    .filter(Boolean)

  savingTags.value = true
  try {
    const updated = await updateMaterialTags(editingMaterial.value.id, nextTags)
    const index = materials.value.findIndex((item) => item.id === updated.id)
    if (index >= 0) materials.value[index] = updated
    if (previewMaterial.value?.id === updated.id) previewMaterial.value = updated
    tagEditorVisible.value = false
    ElMessage.success('标签已更新')
    await loadTags()
  } catch {
    // 统一错误提示
  } finally {
    savingTags.value = false
  }
}

async function openProjectPicker(material) {
  if (!auth.canUseProjects) {
    ElMessage.warning('当前角色无项目权限，无法进入工作台')
    return
  }
  previewVisible.value = false
  pickingMaterial.value = material
  targetProjectId.value = null
  projectPickerVisible.value = true
  projectsLoading.value = true
  try {
    const data = await fetchProjects({ page: 1, page_size: 100 })
    projects.value = data.items || []
  } catch {
    projects.value = []
  } finally {
    projectsLoading.value = false
  }
}

function confirmReference() {
  if (!targetProjectId.value || !pickingMaterial.value) return
  const materialId = pickingMaterial.value.id
  projectPickerVisible.value = false
  router.push({
    name: 'project-workbench',
    params: { id: targetProjectId.value },
    query: { materialId },
  })
}

function goProjects() {
  projectPickerVisible.value = false
  router.push(auth.canUseProjects ? '/projects' : '/materials')
}

onMounted(() => {
  loadMaterials()
  loadTags()
})

onBeforeUnmount(() => {
  if (uploadPreview.value) URL.revokeObjectURL(uploadPreview.value)
})
</script>

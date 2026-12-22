<template>
  <AppShell fluid>
    <div v-loading="projectLoading" class="workbench">
      <!-- 左侧：模板 / 文生图 / 参考图 / 版本 -->
      <aside class="wb-left">
        <div class="wb-left-head">
          <button class="back-link mono" type="button" @click="router.push('/projects')">
            ← 返回项目列表
          </button>
          <p class="eyebrow mono">DESIGN / WORKBENCH</p>
          <h1>{{ project?.name || '设计师工作台' }}</h1>
          <p class="wb-project-meta mono">
            {{ project ? padId(project.id) : 'LOADING…' }}
          </p>
          <p
            v-if="draftHint"
            class="draft-hint mono"
            :class="{ 'is-restored': draftStatus === 'restored' }"
          >
            {{ draftHint }}
          </p>
        </div>

        <section class="wb-section">
          <header class="wb-section-head">
            <span class="eyebrow mono">01 / TEMPLATES</span>
            <h2>模板库</h2>
          </header>
          <div class="template-grid">
            <button
              v-for="(template, index) in templates"
              :key="template.id"
              type="button"
              class="template-card"
              :class="{ active: prompt === template.prompt }"
              @click="applyTemplate(template)"
            >
              <span class="template-index mono">{{ String(index + 1).padStart(2, '0') }}</span>
              <span class="template-name">{{ template.name }}</span>
              <span class="template-style mono">{{ template.style }}</span>
            </button>
          </div>
        </section>

        <section class="wb-section">
          <header class="wb-section-head">
            <span class="eyebrow mono">02 / TEXT-TO-IMAGE</span>
            <h2>文生鞋面</h2>
          </header>
          <el-input
            v-model="prompt"
            type="textarea"
            :rows="4"
            maxlength="500"
            show-word-limit
            placeholder="描述鞋面风格、材质与结构，例如：轻量网布跑鞋鞋面，极简线条"
          />
          <div class="style-row">
            <span class="field-label mono">STYLE</span>
            <el-input v-model="style" size="small" placeholder="极简 / 运动 / 复古" />
          </div>
          <div class="gen-options">
            <label class="gen-option">
              <span class="field-label mono">OUTPUT</span>
              <el-select v-model="outputMode" size="small">
                <el-option label="工程线稿" value="lineart" />
                <el-option label="效果图" value="concept" />
                <el-option label="自动判断" value="auto" />
              </el-select>
            </label>
            <label class="gen-option">
              <span class="field-label mono">CANDIDATES</span>
              <el-select v-model="candidateCount" size="small">
                <el-option v-for="n in 4" :key="n" :label="`${n} 张`" :value="n" />
              </el-select>
            </label>
          </div>
          <el-button
            class="full-btn"
            type="primary"
            :icon="MagicStick"
            :loading="textLoading"
            :disabled="!prompt.trim()"
            @click="handleTextGenerate"
          >
            生成鞋面
          </el-button>
          <div v-if="candidates.length" class="candidate-strip">
            <button
              v-for="(url, index) in candidates"
              :key="url"
              type="button"
              class="candidate-item"
              :class="{ active: url === baseImageUrl }"
              :title="`载入第 ${index + 1} 张候选`"
              @click="applyCandidate(url)"
            >
              <img :src="url" :alt="`候选 ${index + 1}`" />
              <span class="mono">{{ String(index + 1).padStart(2, '0') }}</span>
            </button>
          </div>
        </section>

        <section class="wb-section">
          <header class="wb-section-head">
            <span class="eyebrow mono">03 / IMAGE-TO-IMAGE</span>
            <h2>参考图生成</h2>
            <span v-if="referenceSourceName" class="material-badge mono">
              LIBRARY · {{ referenceSourceName }}
            </span>
          </header>
          <input
            ref="refInputRef"
            type="file"
            accept="image/*"
            hidden
            @change="onRefFileChange"
          />
          <button class="upload-box" type="button" @click="refInputRef?.click()">
            <img v-if="referencePreview" :src="referencePreview" alt="参考图预览" />
            <template v-else>
              <span class="upload-title mono">UPLOAD / IMAGE</span>
              <span>点击上传参考图</span>
            </template>
          </button>
          <el-input
            v-model="refInstruction"
            type="textarea"
            :rows="2"
            maxlength="300"
            placeholder="修改指令，如：改成高帮并增加侧面冲孔"
          />
          <el-button
            class="full-btn"
            :icon="Picture"
            :loading="imageLoading"
            :disabled="!referenceFile || !refInstruction.trim()"
            @click="handleImageGenerate"
          >
            按参考图生成
          </el-button>
        </section>

        <section class="wb-section">
          <header class="wb-section-head">
            <span class="eyebrow mono">04 / VERSIONS</span>
            <h2>项目版本</h2>
          </header>
          <el-button
            class="full-btn"
            plain
            :icon="CollectionTag"
            :loading="savingVersion"
            :disabled="!project || !baseImageUrl"
            @click="handleSaveVersion"
          >
            保存当前版本
          </el-button>
          <div v-if="versions.length" class="version-list">
            <div v-for="version in versions" :key="version.id" class="version-item">
              <div class="version-info">
                <strong>{{ version.name }}</strong>
                <span class="mono">{{ formatDateTime(version.saved_at) }}</span>
              </div>
              <el-button text size="small" @click="restoreSnapshot(version)">
                载入
              </el-button>
            </div>
          </div>
          <p v-else class="muted-hint">暂无保存版本，完成设计后点击保存。</p>
        </section>
      </aside>

      <!-- 中间：2D 画布 -->
      <section class="wb-center">
        <div class="wb-toolbar">
          <div class="wb-title-tabs" role="tablist" aria-label="工作台视图切换">
            <button
              type="button"
              class="wb-view-tab"
              :class="{ active: viewMode === '2d' }"
              role="tab"
              :aria-selected="viewMode === '2d'"
              @click="setViewMode('2d')"
            >
              2D 画布
            </button>
            <button
              type="button"
              class="wb-view-tab"
              :class="{ active: viewMode === '3d' }"
              role="tab"
              :aria-selected="viewMode === '3d'"
              @click="setViewMode('3d')"
            >
              3D 预览 <span class="wb-view-tag mono">360°</span>
            </button>
          </div>
          <div class="wb-actions">
            <el-button
              :icon="CollectionTag"
              :loading="savingVersion"
              :disabled="!baseImageUrl"
              @click="handleSaveVersion"
            >
              保存版本
            </el-button>
            <el-button
              type="primary"
              :icon="DataAnalysis"
              :loading="analyzing"
              :disabled="!baseImageUrl"
              @click="handleAnalyze"
            >
              工艺解析
            </el-button>
          </div>
        </div>

        <div v-if="viewMode === '2d'" class="wb-2d">
        <div class="wb-tools">
          <div class="tool-group">
            <span class="field-label mono">TOOL</span>
            <button
              type="button"
              class="tool-btn"
              :class="{ active: tool === 'select' }"
              @click="tool = 'select'"
            >
              框选区域
            </button>
            <button
              type="button"
              class="tool-btn"
              :class="{ active: tool === 'marker' }"
              @click="tool = 'marker'"
            >
              添加标记
            </button>
            <el-select
              v-if="tool === 'marker'"
              v-model="markerLabel"
              size="small"
              class="marker-select"
            >
              <el-option label="冲孔位" value="冲孔位" />
              <el-option label="车线位" value="车线位" />
              <el-option label="裁片面" value="裁片面" />
              <el-option label="风险点" value="风险点" />
            </el-select>
          </div>

          <div class="repaint-group">
            <el-input
              v-model="repaintInstruction"
              size="small"
              class="repaint-input"
              placeholder="局部重绘指令，如：加深车线、增加冲孔"
            />
            <el-button
              size="small"
              type="primary"
              plain
              :icon="MagicStick"
              :loading="repainting"
              :disabled="!selection"
              @click="handleRepaint"
            >
              局部重绘
            </el-button>
            <el-button v-if="selection" size="small" text @click="selection = null">
              清除选区
            </el-button>
          </div>
        </div>

        <div class="wb-stage">
          <CanvasStage
            ref="canvasRef"
            v-model:markers="markers"
            v-model:selection="selection"
            :image-url="baseImageUrl"
            :repaint-ops="repaintOps"
            :tool="tool"
            :busy="busy"
            @add-marker="addMarkerFromPoint"
            @remove-marker="removeMarker"
            @artboard-ready="onArtboardReady"
          />
        </div>

        <div class="wb-status mono">
          <span>IMG {{ imageSize ? `${imageSize.width}×${imageSize.height}` : '—' }}</span>
          <span>MARKERS {{ markers.length }}</span>
          <span>REPAINT {{ repaintOps.length }}</span>
          <span>
            SELECT
            {{ selection ? `${Math.round(selection.w * 100)}×${Math.round(selection.h * 100)}%` : 'NONE' }}
          </span>
          <span class="status-hint">框选后可局部重绘 · 双击标记删除</span>
        </div>
        </div>

        <div v-if="modelViewerMounted" v-show="viewMode === '3d'" class="wb-3d">
          <Suspense>
            <ModelViewer :active="viewMode === '3d'" />
            <template #fallback>
              <div class="wb-3d-loading mono">LOADING 3D ENGINE…</div>
            </template>
          </Suspense>
        </div>
      </section>

      <!-- 右侧：工艺解析 -->
      <AnalysisPanel :analysis="analysis" />
    </div>
  </AppShell>
</template>

<script setup>
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { CollectionTag, DataAnalysis, MagicStick, Picture } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import CanvasStage from '../components/workbench/CanvasStage.vue'
import AnalysisPanel from '../components/workbench/AnalysisPanel.vue'
import { analyzeImage, generateImage, generateText } from '../api/generate'
import { fetchMaterial } from '../api/materials'
import { fetchProject, updateProject } from '../api/projects'
import { workbenchTemplates } from '../data/workbenchTemplates'
import { canvasToFile } from '../utils/canvas'
import { formatDateTime, padId } from '../utils/format'
import '../styles/workbench.css'

const ModelViewer = defineAsyncComponent(
  () => import('../components/workbench/ModelViewer.vue'),
)

const props = defineProps({
  id: { type: [String, Number], required: true },
})

const router = useRouter()
const route = useRoute()
const projectId = computed(() => Number(props.id))

const project = ref(null)
const projectLoading = ref(true)
const versions = ref([])

const baseImageUrl = ref('')
const repaintOps = ref([])
const markers = ref([])
const selection = ref(null)
const imageSize = ref(null)

const templates = workbenchTemplates
const prompt = ref('')
const style = ref('')
const outputMode = ref('lineart')
const candidateCount = ref(2)
const candidates = ref([])
const refInstruction = ref('保持鞋型，增加侧面冲孔并强化车线细节')
const referenceFile = ref(null)
const referencePreview = ref('')
const referenceSourceName = ref('')
const refInputRef = ref(null)

const tool = ref('select')
const markerLabel = ref('冲孔位')
const repaintInstruction = ref('加深车线并增加冲孔细节')

const textLoading = ref(false)
const imageLoading = ref(false)
const repainting = ref(false)
const analyzing = ref(false)
const savingVersion = ref(false)
const analysis = ref(null)
const canvasRef = ref(null)
const viewMode = ref('2d')
const modelViewerMounted = ref(false)

function setViewMode(mode) {
  viewMode.value = mode
  if (mode === '3d') modelViewerMounted.value = true
}

const busy = computed(
  () =>
    textLoading.value ||
    imageLoading.value ||
    repainting.value ||
    analyzing.value,
)

async function loadProject() {
  projectLoading.value = true
  suppressAutosave.value = true
  try {
    const data = await fetchProject(props.id)
    project.value = data
    const meta = data.meta || {}
    versions.value = Array.isArray(meta.versions) ? meta.versions : []
    if (meta.last_workbench) {
      restoreSnapshot(meta.last_workbench, { silent: true })
    }
    // 载入后端保存的最近一次工艺解析结果
    if (data.craft_result) {
      analysis.value = data.craft_result
    }
  } catch {
    project.value = null
  } finally {
    projectLoading.value = false
  }
  // 服务端已保存版本作为“无改动”基线
  lastSavedSignature.value = currentSignature.value
  await resolveDraft()
  suppressAutosave.value = false
}

function applyTemplate(template) {
  prompt.value = template.prompt
  style.value = template.style
}

// 替换基础图时清空重绘 / 标记 / 解析结果
function setBaseImage(url) {
  baseImageUrl.value = url
  repaintOps.value = []
  markers.value = []
  selection.value = null
  analysis.value = null
  imageSize.value = null
  candidates.value = []
}

// 点击候选图：保留候选列表，只切换当前画布底图
function applyCandidate(url) {
  const list = [...candidates.value]
  setBaseImage(url)
  candidates.value = list
}

function notifyGeneration(result, fallbackText) {
  const message = result?.message || fallbackText
  if (result?.fallback) {
    ElMessage.warning(message)
  } else {
    ElMessage.success(message)
  }
}

async function handleTextGenerate() {
  if (!prompt.value.trim()) {
    ElMessage.warning('请先输入鞋面描述')
    return
  }
  textLoading.value = true
  try {
    const result = await generateText({
      prompt: prompt.value.trim(),
      style: style.value.trim(),
      projectId: projectId.value,
      count: candidateCount.value,
      outputMode: outputMode.value,
    })
    setBaseImage(result.image_url)
    candidates.value = result.images?.length ? result.images : [result.image_url]
    notifyGeneration(result, '鞋面已生成')
  } catch {
    // 错误提示由 http 拦截器统一处理
  } finally {
    textLoading.value = false
  }
}

function onRefFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.error('请上传图片文件')
    return
  }
  if (file.size > 15 * 1024 * 1024) {
    ElMessage.error('参考图不能超过 15MB')
    return
  }
  if (referencePreview.value) URL.revokeObjectURL(referencePreview.value)
  referenceFile.value = file
  referencePreview.value = URL.createObjectURL(file)
  referenceSourceName.value = ''
}

// 从素材库跳转时：把素材图片下载为 File，直接填入参考图区域
async function applyMaterialFromQuery() {
  const materialId = route.query.materialId
  if (!materialId) return
  try {
    const material = await fetchMaterial(materialId)
    const response = await fetch(material.image_url)
    if (!response.ok) throw new Error('素材图片加载失败')
    const blob = await response.blob()
    const file = new File([blob], `material-${material.id}.png`, {
      type: blob.type || 'image/png',
    })
    if (referencePreview.value) URL.revokeObjectURL(referencePreview.value)
    referenceFile.value = file
    referencePreview.value = URL.createObjectURL(file)
    referenceSourceName.value = material.name
    refInstruction.value = `参考素材「${material.name}」，保持鞋型并生成新的鞋面方案`
    ElMessage.success(`已从素材库载入：${material.name}`)
  } catch (error) {
    if (!error?.response) {
      ElMessage.error('素材载入失败，请返回素材库重试')
    }
  }
}

async function handleImageGenerate() {
  if (!referenceFile.value) {
    ElMessage.warning('请先上传参考图')
    return
  }
  if (!refInstruction.value.trim()) {
    ElMessage.warning('请输入修改指令')
    return
  }
  imageLoading.value = true
  try {
    const result = await generateImage({
      file: referenceFile.value,
      instruction: refInstruction.value.trim(),
      projectId: projectId.value,
      outputMode: outputMode.value,
    })
    setBaseImage(result.image_url)
    candidates.value = result.images?.length ? result.images : [result.image_url]
    notifyGeneration(result, '图生鞋面已生成')
  } catch {
    // 统一错误提示
  } finally {
    imageLoading.value = false
  }
}

function onArtboardReady(size) {
  imageSize.value = size
}

function addMarkerFromPoint(point) {
  markers.value = [
    ...markers.value,
    {
      id: `m_${Date.now()}_${Math.random().toString(16).slice(2, 6)}`,
      label: markerLabel.value,
      x: point.x,
      y: point.y,
    },
  ]
}

function removeMarker(id) {
  markers.value = markers.value.filter((marker) => marker.id !== id)
}

// 局部重绘：裁剪选区 → 图生图 → 叠加到原位置
async function handleRepaint() {
  if (!baseImageUrl.value || !canvasRef.value) {
    ElMessage.warning('请先生成鞋面')
    return
  }
  if (!selection.value || selection.value.w < 0.02 || selection.value.h < 0.02) {
    ElMessage.warning('请先在画布上框选重绘区域')
    return
  }
  if (!repaintInstruction.value.trim()) {
    ElMessage.warning('请输入局部重绘指令')
    return
  }

  repainting.value = true
  const currentSelection = { ...selection.value }
  try {
    const canvas = await canvasRef.value.exportSelectionCanvas(currentSelection)
    const file = await canvasToFile(canvas, 'repaint-region.png')
    const result = await generateImage({
      file,
      instruction: repaintInstruction.value.trim(),
      projectId: projectId.value,
    })
    repaintOps.value = [
      ...repaintOps.value,
      {
        ...currentSelection,
        image_url: result.image_url,
        instruction: repaintInstruction.value.trim(),
      },
    ]
    selection.value = null
    analysis.value = null
    ElMessage.success('局部重绘完成')
  } catch (error) {
    if (!error?.response) {
      ElMessage.error(error?.message || '局部重绘失败')
    }
  } finally {
    repainting.value = false
  }
}

// 工艺解析：合成当前画布后上传分析
async function handleAnalyze() {
  if (!baseImageUrl.value || !canvasRef.value) {
    ElMessage.warning('请先生成鞋面')
    return
  }
  analyzing.value = true
  try {
    const canvas = await canvasRef.value.exportComposedCanvas({ maxSide: 1600 })
    const file = await canvasToFile(canvas, 'workbench-analyze.png')
    analysis.value = await analyzeImage({
      file,
      projectId: projectId.value,
    })
    ElMessage.success('工艺解析完成')
  } catch (error) {
    if (!error?.response) {
      ElMessage.error(error?.message || '工艺解析失败')
    }
  } finally {
    analyzing.value = false
  }
}

function buildSnapshot(name) {
  return {
    id: `v_${Date.now()}_${Math.random().toString(16).slice(2, 6)}`,
    name,
    saved_at: new Date().toISOString(),
    base_image: baseImageUrl.value,
    repaint_ops: repaintOps.value.map((op) => ({ ...op })),
    markers: markers.value.map((marker) => ({ ...marker })),
    prompt: prompt.value,
    style: style.value,
    ref_instruction: refInstruction.value,
    analysis_summary: analysis.value?.summary || null,
  }
}

// ---------- 工作台草稿：按项目维度暂存到 localStorage ----------
const DRAFT_PREFIX = 'shoe_design_workbench_draft_'
const DRAFT_DEBOUNCE = 600

const draftKey = computed(() => `${DRAFT_PREFIX}${projectId.value}`)
const draftStatus = ref('')
const draftSavedAt = ref('')
const lastSavedSignature = ref('')
const suppressAutosave = ref(true)
const draftPrompting = ref(false)
let draftTimer = null

// 只比较会进入快照的业务字段，避免 id / saved_at 造成误判
function snapshotSignature(snapshot) {
  if (!snapshot) return ''
  const repaintOps = Array.isArray(snapshot.repaint_ops) ? snapshot.repaint_ops : []
  const markers = Array.isArray(snapshot.markers) ? snapshot.markers : []
  return JSON.stringify({
    base_image: snapshot.base_image || '',
    repaint_ops: repaintOps.map((op) => [
      Number(op?.x) || 0,
      Number(op?.y) || 0,
      Number(op?.w) || 0,
      Number(op?.h) || 0,
      op?.image_url || '',
    ]),
    markers: markers.map((marker) => [
      marker?.label || '',
      Number(marker?.x) || 0,
      Number(marker?.y) || 0,
    ]),
    prompt: snapshot.prompt || '',
    style: snapshot.style || '',
    ref_instruction: snapshot.ref_instruction || '',
  })
}

const currentSignature = computed(() =>
  snapshotSignature({
    base_image: baseImageUrl.value,
    repaint_ops: repaintOps.value,
    markers: markers.value,
    prompt: prompt.value,
    style: style.value,
    ref_instruction: refInstruction.value,
  }),
)

const hasUnsavedChanges = computed(
  () => !projectLoading.value && currentSignature.value !== lastSavedSignature.value,
)

const draftHint = computed(() => {
  if (draftStatus.value === 'restored') return '草稿已恢复'
  if (draftStatus.value === 'saved') {
    return draftSavedAt.value
      ? `草稿已自动保存 · ${formatDateTime(draftSavedAt.value)}`
      : '草稿已自动保存'
  }
  return ''
})

function clearDraftTimer() {
  if (draftTimer) {
    clearTimeout(draftTimer)
    draftTimer = null
  }
}

// 清除本地草稿，存储异常不影响工作台继续使用
function clearDraft() {
  clearDraftTimer()
  try {
    localStorage.removeItem(draftKey.value)
  } catch {
    // 隐私模式或存储被禁用时忽略
  }
  draftSavedAt.value = ''
  draftStatus.value = ''
}

// 读取并校验草稿，损坏数据直接丢弃
function readDraft() {
  let raw = ''
  try {
    raw = localStorage.getItem(draftKey.value) || ''
  } catch {
    return null
  }
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('invalid draft')
    }
    if (typeof parsed.base_image !== 'string') {
      throw new Error('invalid draft')
    }
    return {
      ...parsed,
      repaint_ops: Array.isArray(parsed.repaint_ops) ? parsed.repaint_ops : [],
      markers: Array.isArray(parsed.markers) ? parsed.markers : [],
      prompt: typeof parsed.prompt === 'string' ? parsed.prompt : '',
      style: typeof parsed.style === 'string' ? parsed.style : '',
      ref_instruction:
        typeof parsed.ref_instruction === 'string' ? parsed.ref_instruction : '',
    }
  } catch {
    try {
      localStorage.removeItem(draftKey.value)
    } catch {
      // ignore
    }
    return null
  }
}

function persistDraft() {
  draftTimer = null
  if (projectLoading.value) return
  // 与最近一次已保存版本一致时不再保留草稿
  if (currentSignature.value === lastSavedSignature.value) {
    clearDraft()
    return
  }
  try {
    const draft = buildSnapshot('草稿')
    localStorage.setItem(draftKey.value, JSON.stringify(draft))
    draftSavedAt.value = draft.saved_at
    draftStatus.value = 'saved'
  } catch {
    // 存储不可用或超出配额：静默降级，不阻断编辑
  }
}

function scheduleDraftSave() {
  clearDraftTimer()
  draftTimer = setTimeout(persistDraft, DRAFT_DEBOUNCE)
}

// 把尚未落盘的改动立即写入草稿（路由离开 / 页面卸载时调用）
function flushDraft() {
  if (!draftTimer) return
  clearDraftTimer()
  persistDraft()
}

watch(currentSignature, () => {
  if (suppressAutosave.value) return
  scheduleDraftSave()
})

// 进入项目时：草稿与已保存版本不一致才询问是否恢复
async function resolveDraft() {
  const draft = readDraft()
  if (!draft) return
  if (snapshotSignature(draft) === lastSavedSignature.value) {
    clearDraft()
    return
  }
  draftPrompting.value = true
  try {
    await ElMessageBox.confirm(
      `检测到本项目有未保存的草稿（${formatDateTime(draft.saved_at)}），是否恢复？`,
      '发现未保存草稿',
      {
        confirmButtonText: '恢复草稿',
        cancelButtonText: '丢弃草稿',
        distinguishCancelAndClose: true,
        type: 'info',
      },
    )
    restoreSnapshot(draft, { silent: true })
    draftStatus.value = 'restored'
    ElMessage.success('已恢复草稿')
  } catch (action) {
    if (action === 'cancel') {
      clearDraft()
      ElMessage.info('已丢弃草稿')
    } else {
      // 关闭弹窗：保留草稿，不打断当前编辑
      draftStatus.value = ''
    }
  } finally {
    draftPrompting.value = false
  }
}

// 保存版本：写入项目 meta.versions 与 last_workbench
async function handleSaveVersion() {
  if (!project.value) {
    ElMessage.warning('项目尚未加载完成')
    return
  }
  if (!baseImageUrl.value) {
    ElMessage.warning('当前没有可保存的鞋面图')
    return
  }

  let versionName = ''
  try {
    const result = await ElMessageBox.prompt('为当前画布保存一个版本快照', '保存项目版本', {
      confirmButtonText: '保存',
      cancelButtonText: '取消',
      inputValue: `版本 ${String(versions.value.length + 1).padStart(2, '0')}`,
      inputValidator: (value) => (value && value.trim() ? true : '请输入版本名称'),
    })
    versionName = result.value.trim()
  } catch {
    return
  }

  savingVersion.value = true
  try {
    const snapshot = buildSnapshot(versionName)
    const nextVersions = [snapshot, ...versions.value].slice(0, 12)
    const meta = {
      ...(project.value.meta || {}),
      versions: nextVersions,
      last_workbench: snapshot,
    }
    const payload = { meta }
    if (snapshot.base_image) payload.cover_image = snapshot.base_image

    const updated = await updateProject(projectId.value, payload)
    project.value = updated
    versions.value = nextVersions
    // 保存成功后基线前移，并清理本地草稿
    lastSavedSignature.value = currentSignature.value
    clearDraft()
    ElMessage.success('版本已保存')
  } catch {
    // 统一错误提示
  } finally {
    savingVersion.value = false
  }
}

function restoreSnapshot(snapshot, { silent = false } = {}) {
  if (!snapshot) return
  baseImageUrl.value = snapshot.base_image || ''
  repaintOps.value = Array.isArray(snapshot.repaint_ops)
    ? snapshot.repaint_ops.map((op) => ({ ...op }))
    : []
  markers.value = Array.isArray(snapshot.markers)
    ? snapshot.markers.map((marker) => ({ ...marker }))
    : []
  prompt.value = snapshot.prompt || ''
  style.value = snapshot.style || ''
  refInstruction.value = snapshot.ref_instruction || refInstruction.value
  selection.value = null
  analysis.value = null
  imageSize.value = null
  if (!silent) {
    ElMessage.success(`已载入版本「${snapshot.name}」`)
  }
}

// ---------- 离开工作台的未保存提醒 ----------
// 站内路由切换：有未保存改动才拦截确认
onBeforeRouteLeave(async () => {
  if (!hasUnsavedChanges.value || draftPrompting.value) return true
  flushDraft()
  try {
    await ElMessageBox.confirm(
      '当前画布有尚未保存的改动，离开后草稿仍会保留，重新进入项目时可恢复。确定离开吗？',
      '有未保存的改动',
      {
        confirmButtonText: '离开',
        cancelButtonText: '留在此页',
        type: 'warning',
      },
    )
    return true
  } catch {
    return false
  }
})

// 浏览器关闭 / 刷新：交给原生弹窗确认
function handleBeforeUnload(event) {
  if (!hasUnsavedChanges.value) return
  flushDraft()
  event.preventDefault()
  event.returnValue = ''
}

onMounted(async () => {
  window.addEventListener('beforeunload', handleBeforeUnload)
  await loadProject()
  await applyMaterialFromQuery()
})
onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', handleBeforeUnload)
  // 卸载时把尚未落盘的改动立即写入草稿
  flushDraft()
  if (referencePreview.value) URL.revokeObjectURL(referencePreview.value)
})
</script>

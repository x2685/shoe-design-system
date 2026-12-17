<template>
  <AppShell fluid>
    <div class="bom-page">
      <header class="bom-head">
        <div>
          <p class="eyebrow mono">BOM / MATERIAL</p>
          <h1>BOM 物料核算</h1>
          <p class="page-meta mono">PIECES · LOSS · FABRIC · ACCESSORIES</p>
        </div>
        <div class="bom-head-actions">
          <el-button :icon="Refresh" @click="loadHistory">刷新记录</el-button>
          <el-button
            type="primary"
            :icon="DataAnalysis"
            :loading="calculating"
            :disabled="!sourceAnalysis"
            @click="runCalculation"
          >
            核算 BOM
          </el-button>
          <el-button
            :icon="Download"
            :loading="exporting"
            :disabled="!result || exporting"
            @click="exportCsv"
          >
            导出 CSV
          </el-button>
        </div>
      </header>

      <div class="bom-layout">
        <aside class="bom-side">
          <!-- 裁片来源 -->
          <section class="bom-card">
            <header class="bom-card-head">
              <span class="eyebrow mono">01 / SOURCE</span>
              <h2>裁片来源</h2>
            </header>

            <div class="source-tabs">
              <button
                v-if="auth.canUseProjects"
                type="button"
                class="source-tab"
                :class="{ active: sourceMode === 'project' }"
                @click="sourceMode = 'project'"
              >
                项目解析
              </button>
              <button
                type="button"
                class="source-tab"
                :class="{ active: sourceMode === 'upload' }"
                @click="sourceMode = 'upload'"
              >
                上传解析
              </button>
            </div>

            <template v-if="sourceMode === 'project'">
              <el-select
                v-model="selectedProjectId"
                placeholder="选择项目"
                size="small"
                style="width: 100%"
                @change="loadProjectSource"
              >
                <el-option
                  v-for="project in projects"
                  :key="project.id"
                  :label="`${padId(project.id)} · ${project.name}`"
                  :value="project.id"
                />
              </el-select>
              <p class="bom-hint">读取项目最近一次工艺解析的裁片坐标。</p>
            </template>

            <template v-else>
              <input
                ref="sourceFileRef"
                type="file"
                accept="image/*"
                hidden
                @change="onSourceFileChange"
              />
              <button class="bom-dropzone" type="button" @click="sourceFileRef?.click()">
                <img v-if="sourcePreview" :src="sourcePreview" alt="鞋面图预览" />
                <template v-else>
                  <span class="mono dropzone-eyebrow">UPLOAD / UPPER</span>
                  <span>上传鞋面图，解析裁片</span>
                  <span class="bom-hint mono">JPG / PNG，最大 15MB</span>
                </template>
              </button>
              <el-button
                class="full-btn"
                :loading="analyzing"
                :disabled="!sourceFile"
                @click="analyzeSourceFile"
              >
                解析裁片
              </el-button>
            </template>

            <div v-if="sourceAnalysis" class="source-result">
              <img
                v-if="sourceAnalysis.annotated_image_url"
                :src="sourceAnalysis.annotated_image_url"
                alt="裁片解析结果"
              />
              <div class="source-result-copy">
                <strong class="mono">
                  PIECES {{ sourceAnalysis.summary?.piece_count ?? sourceAnalysis.pieces?.length ?? 0 }}
                </strong>
                <span class="mono">{{ sourceLabel }}</span>
              </div>
            </div>
            <p v-else class="bom-hint">尚未读取裁片数据。</p>
          </section>

          <!-- 核算参数 -->
          <section class="bom-card">
            <header class="bom-card-head">
              <span class="eyebrow mono">02 / PARAMETERS</span>
              <h2>核算参数</h2>
            </header>

            <div class="param-grid">
              <label class="param-field">
                <span class="param-label mono">LOSS / 损耗率 (%)</span>
                <el-input-number
                  v-model="params.lossRate"
                  size="small"
                  :min="0"
                  :max="100"
                  :step="1"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">MM / 像素系数</span>
                <el-input-number
                  v-model="params.mmPerPixel"
                  size="small"
                  :min="0.01"
                  :max="10"
                  :step="0.01"
                  :precision="2"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">WIDTH / 门幅 (mm)</span>
                <el-input-number
                  v-model="params.fabricWidth"
                  size="small"
                  :min="100"
                  :max="10000"
                  :step="10"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">UTIL / 排料利用率 (%)</span>
                <el-input-number
                  v-model="params.utilization"
                  size="small"
                  :min="1"
                  :max="100"
                  :step="1"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">STITCH / 车线总长 (mm)</span>
                <el-input-number
                  v-model="params.stitchLength"
                  size="small"
                  :min="0"
                  :step="10"
                  :precision="1"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">HOLES / 冲孔数量</span>
                <el-input-number
                  v-model="params.holeCount"
                  size="small"
                  :min="0"
                  :step="1"
                  controls-position="right"
                />
              </label>
            </div>

            <div class="switch-row">
              <span class="param-label mono">ACCESSORIES / 计算辅料</span>
              <el-switch v-model="params.includeAccessories" />
            </div>

            <div class="price-grid">
              <label class="param-field">
                <span class="param-label mono">面料单价 (元/米)</span>
                <el-input-number
                  v-model="params.fabricPrice"
                  size="small"
                  :min="0"
                  :step="0.1"
                  :precision="2"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">缝线单价 (元/米)</span>
                <el-input-number
                  v-model="params.threadPrice"
                  size="small"
                  :min="0"
                  :step="0.1"
                  :precision="2"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">冲孔件单价 (元/个)</span>
                <el-input-number
                  v-model="params.holePrice"
                  size="small"
                  :min="0"
                  :step="0.01"
                  :precision="2"
                  controls-position="right"
                />
              </label>
              <label class="param-field">
                <span class="param-label mono">粘合胶单价 (元/kg)</span>
                <el-input-number
                  v-model="params.gluePrice"
                  size="small"
                  :min="0"
                  :step="0.1"
                  :precision="2"
                  controls-position="right"
                />
              </label>
            </div>
          </section>

          <!-- 历史记录 -->
          <section class="bom-card">
            <header class="bom-card-head">
              <span class="eyebrow mono">03 / HISTORY</span>
              <h2>核算记录</h2>
            </header>

            <div v-if="history.length" class="bom-history">
              <div
                v-for="record in history"
                :key="record.bom_id"
                class="history-item"
                :class="{ active: result?.bom_id === record.bom_id }"
              >
                <button
                  type="button"
                  class="history-select"
                  @click="loadRecord(record.bom_id)"
                >
                  <div class="history-top">
                    <strong class="mono">#{{ record.bom_id }}</strong>
                    <span class="mono">{{ formatDateTime(record.created_at) }}</span>
                  </div>
                  <div class="history-meta mono">
                    <span>{{ record.piece_count }} 裁片</span>
                    <span>{{ formatDecimal(record.fabric_length_m, 3) }} m</span>
                    <span>¥{{ formatDecimal(record.total_cost, 2) }}</span>
                  </div>
                </button>
                <el-button
                  class="history-delete"
                  type="danger"
                  link
                  size="small"
                  :icon="Delete"
                  :loading="deletingId === record.bom_id"
                  :disabled="deletingId !== null && deletingId !== record.bom_id"
                  :title="`删除记录 #${record.bom_id}`"
                  :aria-label="`删除记录 #${record.bom_id}`"
                  @click="handleDeleteRecord(record)"
                />
              </div>
            </div>
            <p v-else class="bom-hint">暂无核算记录。</p>

            <el-pagination
              v-if="historyTotal > historyPageSize"
              class="history-pager"
              small
              layout="prev, pager, next"
              :current-page="historyPage"
              :page-size="historyPageSize"
              :total="historyTotal"
              @current-change="handleHistoryPage"
            />
          </section>
        </aside>

        <main class="bom-main">
          <div v-if="!result" class="bom-empty grid-surface">
            <p class="state-code mono">BOM / NO DATA</p>
            <h3>等待核算</h3>
            <p>读取裁片数据并设置损耗、门幅等参数，点击「核算 BOM」生成物料清单。</p>
          </div>

          <template v-else>
            <section class="bom-summary">
              <div class="summary-copy">
                <p class="eyebrow mono">RESULT / #{{ result.bom_id }}</p>
                <h2>物料核算结果</h2>
                <p class="summary-text">{{ result.summary_text }}</p>
              </div>
              <div class="summary-stats">
                <div class="stat">
                  <span class="mono">裁片</span>
                  <strong>{{ result.piece_count }}</strong>
                </div>
                <div class="stat">
                  <span class="mono">净面积 m²</span>
                  <strong>{{ formatDecimal(result.net_area_m2, 4) }}</strong>
                </div>
                <div class="stat">
                  <span class="mono">含损耗 m²</span>
                  <strong>{{ formatDecimal(result.gross_area_m2, 4) }}</strong>
                </div>
                <div class="stat">
                  <span class="mono">面料用量 m</span>
                  <strong>{{ formatDecimal(result.fabric_length_m, 3) }}</strong>
                </div>
                <div class="stat">
                  <span class="mono">预估金额</span>
                  <strong>¥{{ formatDecimal(result.total_cost, 2) }}</strong>
                </div>
              </div>
            </section>

            <section class="bom-card result-card">
              <header class="bom-card-head">
                <span class="eyebrow mono">FABRIC / USAGE</span>
                <h2>面料用量</h2>
              </header>
              <el-table :data="fabricItems" size="small" border empty-text="暂无面料明细">
                <el-table-column prop="name" label="名称" min-width="100" />
                <el-table-column prop="spec" label="规格" min-width="170" />
                <el-table-column label="用量" width="110">
                  <template #default="{ row }">
                    {{ formatDecimal(row.quantity, 3) }} {{ row.unit }}
                  </template>
                </el-table-column>
                <el-table-column label="单价" width="90">
                  <template #default="{ row }">¥{{ formatDecimal(row.unit_price, 2) }}</template>
                </el-table-column>
                <el-table-column label="金额" width="100">
                  <template #default="{ row }">¥{{ formatDecimal(row.amount, 2) }}</template>
                </el-table-column>
                <el-table-column prop="remark" label="备注" min-width="240" show-overflow-tooltip />
              </el-table>
            </section>

            <section class="bom-card result-card">
              <header class="bom-card-head">
                <span class="eyebrow mono">ACCESSORY / LIST</span>
                <h2>辅料清单</h2>
              </header>
              <el-table :data="accessoryItems" size="small" border empty-text="暂无辅料明细">
                <el-table-column prop="name" label="名称" min-width="100" />
                <el-table-column prop="spec" label="规格" min-width="150" />
                <el-table-column label="用量" width="110">
                  <template #default="{ row }">
                    {{ formatDecimal(row.quantity, 3) }} {{ row.unit }}
                  </template>
                </el-table-column>
                <el-table-column label="单价" width="90">
                  <template #default="{ row }">¥{{ formatDecimal(row.unit_price, 2) }}</template>
                </el-table-column>
                <el-table-column label="金额" width="100">
                  <template #default="{ row }">¥{{ formatDecimal(row.amount, 2) }}</template>
                </el-table-column>
                <el-table-column prop="remark" label="预估说明" min-width="220" show-overflow-tooltip />
              </el-table>
            </section>

            <section class="bom-card result-card">
              <header class="bom-card-head">
                <span class="eyebrow mono">LOSS / PIECES</span>
                <h2>损耗预估与裁片明细</h2>
              </header>

              <div class="loss-strip">
                <span>净面积 {{ formatDecimal(result.net_area_m2, 4) }} m²</span>
                <span>损耗系数 {{ formatDecimal(result.loss_rate * 100, 1) }}%</span>
                <span>含损耗面积 {{ formatDecimal(result.gross_area_m2, 4) }} m²</span>
                <span>损耗面积 {{ formatDecimal(lossArea, 4) }} m²</span>
              </div>

              <el-table :data="result.pieces" size="small" border>
                <el-table-column prop="name" label="裁片" min-width="120" />
                <el-table-column prop="material" label="物料" width="100" />
                <el-table-column label="面积 mm²" width="120">
                  <template #default="{ row }">{{ formatDecimal(row.area_mm2, 2) }}</template>
                </el-table-column>
                <el-table-column label="面积 m²" width="110">
                  <template #default="{ row }">{{ formatDecimal(row.area_m2, 4) }}</template>
                </el-table-column>
                <el-table-column label="周长 mm" width="110">
                  <template #default="{ row }">{{ formatDecimal(row.perimeter_mm, 2) }}</template>
                </el-table-column>
              </el-table>
            </section>
          </template>
        </main>
      </div>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DataAnalysis, Delete, Download, Refresh } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import { analyzeImage } from '../api/generate'
import {
  calculateBom,
  deleteBomRecord,
  exportBomCsv,
  fetchBomRecord,
  fetchBomRecords,
} from '../api/bom'
import { fetchProject, fetchProjects } from '../api/projects'
import { useAuthStore } from '../stores/auth'
import { formatDateTime, formatDecimal, padId } from '../utils/format'
import '../styles/bom.css'

const auth = useAuthStore()

const sourceMode = ref(auth.canUseProjects ? 'project' : 'upload')
const projects = ref([])
const selectedProjectId = ref(null)
const sourceFileRef = ref(null)
const sourceFile = ref(null)
const sourcePreview = ref('')
const sourceAnalysis = ref(null)
const sourceLabel = ref('')
const analyzing = ref(false)
const calculating = ref(false)
const exporting = ref(false)
const deletingId = ref(null)

const result = ref(null)
const history = ref([])
const historyTotal = ref(0)
const historyPage = ref(1)
const historyPageSize = ref(5)

const stitchPx = ref(0)
const params = reactive({
  lossRate: 8,
  mmPerPixel: 0.2,
  fabricWidth: 1400,
  utilization: 85,
  includeAccessories: true,
  stitchLength: 0,
  holeCount: 0,
  fabricPrice: 0,
  threadPrice: 0,
  holePrice: 0,
  gluePrice: 0,
})

const fabricItems = computed(() =>
  (result.value?.items || []).filter((item) => item.category === '面料'),
)
const accessoryItems = computed(() =>
  (result.value?.items || []).filter((item) => item.category === '辅料'),
)
const lossArea = computed(() => {
  if (!result.value) return 0
  return Math.max(0, (result.value.gross_area_m2 || 0) - (result.value.net_area_m2 || 0))
})

async function loadProjects() {
  try {
    const data = await fetchProjects({ page: 1, page_size: 100 })
    projects.value = data.items || []
  } catch {
    projects.value = []
  }
}

async function loadHistory() {
  try {
    const data = await fetchBomRecords({
      page: historyPage.value,
      page_size: historyPageSize.value,
    })
    history.value = data.items || []
    historyTotal.value = data.total || 0
    return true
  } catch {
    history.value = []
    historyTotal.value = 0
    return false
  }
}

function handleHistoryPage(nextPage) {
  historyPage.value = nextPage
  loadHistory()
}

async function loadProjectSource(projectId) {
  if (!projectId) return
  try {
    const project = await fetchProject(projectId)
    if (!project.craft_result) {
      sourceAnalysis.value = null
      sourceLabel.value = `${padId(project.id)} · ${project.name}`
      result.value = null
      ElMessage.warning('该项目还没有工艺解析结果，请先在设计工作台执行工艺解析')
      return
    }
    applySource(project.craft_result, `${padId(project.id)} · ${project.name}`)
    ElMessage.success('已读取项目裁片数据')
  } catch {
    // 统一错误提示
  }
}

function applySource(analysis, label) {
  sourceAnalysis.value = analysis
  sourceLabel.value = label
  result.value = null

  const summary = analysis.summary || {}
  params.holeCount = Number(summary.hole_count ?? (analysis.holes?.length || 0)) || 0
  stitchPx.value = (analysis.stitch_lines || []).reduce(
    (sum, line) => sum + (Number(line.length_px) || 0),
    0,
  )
  params.stitchLength = Math.round(stitchPx.value * Number(params.mmPerPixel) * 100) / 100
}

// 修改像素系数时同步重算车线总长
watch(
  () => params.mmPerPixel,
  (value) => {
    if (stitchPx.value > 0) {
      params.stitchLength = Math.round(stitchPx.value * (Number(value) || 0) * 100) / 100
    }
  },
)

function onSourceFileChange(event) {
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
  if (sourcePreview.value) URL.revokeObjectURL(sourcePreview.value)
  sourceFile.value = file
  sourcePreview.value = URL.createObjectURL(file)
  sourceAnalysis.value = null
  sourceLabel.value = ''
  result.value = null
}

async function analyzeSourceFile() {
  if (!sourceFile.value) {
    ElMessage.warning('请先上传鞋面图')
    return
  }
  analyzing.value = true
  try {
    const analysis = await analyzeImage({ file: sourceFile.value })
    applySource(analysis, sourceFile.value.name)
    ElMessage.success(
      `裁片解析完成：${analysis.summary?.piece_count ?? analysis.pieces?.length ?? 0} 块`,
    )
  } catch {
    // 统一错误提示
  } finally {
    analyzing.value = false
  }
}

function buildPieces() {
  return (sourceAnalysis.value?.pieces || [])
    .map((piece) => ({
      name: piece.name || '裁片',
      material: piece.material || '面料',
      polygon: piece.pixel_polygon || piece.polygon || [],
    }))
    .filter((piece) => Array.isArray(piece.polygon) && piece.polygon.length >= 3)
}

async function runCalculation() {
  if (!sourceAnalysis.value) {
    ElMessage.warning('请先读取裁片数据')
    return
  }
  const pieces = buildPieces()
  if (!pieces.length) {
    ElMessage.warning('没有可用的裁片坐标')
    return
  }
  if (params.lossRate < 0 || params.lossRate > 100) {
    ElMessage.warning('损耗率需在 0~100% 之间')
    return
  }
  if (params.utilization <= 0 || params.utilization > 100) {
    ElMessage.warning('排料利用率需在 1~100% 之间')
    return
  }
  if (params.mmPerPixel <= 0 || params.fabricWidth <= 0) {
    ElMessage.warning('像素系数与门幅必须大于 0')
    return
  }

  const analysisId = Number(sourceAnalysis.value.analysis_id)
  calculating.value = true
  try {
    result.value = await calculateBom({
      project_id: sourceMode.value === 'project' ? selectedProjectId.value : null,
      analysis_id:
        Number.isFinite(analysisId) && analysisId > 0 ? analysisId : null,
      pieces,
      coordinate_type: 'pixel',
      mm_per_pixel: Number(params.mmPerPixel),
      loss_rate: Number(params.lossRate) / 100,
      fabric_width_mm: Number(params.fabricWidth),
      fabric_utilization: Number(params.utilization) / 100,
      include_accessories: params.includeAccessories,
      stitch_length_mm: Number(params.stitchLength) > 0 ? Number(params.stitchLength) : null,
      hole_count: Number(params.holeCount) >= 0 ? Number(params.holeCount) : null,
      fabric_price_per_m: Number(params.fabricPrice) || 0,
      thread_price_per_m: Number(params.threadPrice) || 0,
      hole_price_per_piece: Number(params.holePrice) || 0,
      glue_price_per_kg: Number(params.gluePrice) || 0,
    })
    ElMessage.success(`BOM 核算完成：#${result.value.bom_id}`)
    historyPage.value = 1
    await loadHistory()
  } catch {
    // 统一错误提示
  } finally {
    calculating.value = false
  }
}

async function loadRecord(bomId) {
  try {
    result.value = await fetchBomRecord(bomId)
    ElMessage.success(`已载入 BOM 记录 #${bomId}`)
  } catch {
    // 统一错误提示
  }
}

function getHeader(headers, name) {
  if (!headers) return ''
  if (typeof headers.get === 'function') return headers.get(name) || ''
  return headers[name] || headers[name.toLowerCase()] || ''
}

function filenameFromContentDisposition(disposition) {
  if (!disposition) return ''
  // 优先解析 RFC 5987 的 filename*，其次解析普通 filename
  const utf8Match = /filename\*\s*=\s*([^;]+)/i.exec(disposition)
  if (utf8Match) {
    const raw = utf8Match[1].trim().replace(/^"|"$/g, '').replace(/^UTF-8''/i, '')
    try {
      return decodeURIComponent(raw)
    } catch {
      // 解码失败时继续尝试普通 filename
    }
  }
  const quotedMatch = /filename\s*=\s*"((?:[^"\\]|\\.)*)"/i.exec(disposition)
  if (quotedMatch) return quotedMatch[1].replace(/\\(.)/g, '$1')
  const plainMatch = /filename\s*=\s*([^;]+)/i.exec(disposition)
  return plainMatch ? plainMatch[1].trim() : ''
}

function fallbackCsvFilename(bomId) {
  const now = new Date()
  const pad = (num) => String(num).padStart(2, '0')
  const date = `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}`
  return `BOM_${bomId}_${date}.csv`
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

async function readErrorDetail(error) {
  const data = error?.response?.data
  if (typeof Blob !== 'undefined' && data instanceof Blob) {
    try {
      const parsed = JSON.parse(await data.text())
      return typeof parsed?.detail === 'string' ? parsed.detail : ''
    } catch {
      return ''
    }
  }
  return typeof data?.detail === 'string' ? data.detail : ''
}

async function resolveErrorMessage(error, fallback) {
  const status = error?.response?.status
  if (status === 401) return '登录状态已失效，请重新登录'
  const detail = await readErrorDetail(error)
  if (detail) return detail
  if (status === 403) return '当前角色无权执行该操作'
  return fallback
}

async function exportCsv() {
  if (!result.value || exporting.value) return
  const bomId = result.value.bom_id
  exporting.value = true
  try {
    const { blob, headers } = await exportBomCsv(bomId)
    const headerFilename = filenameFromContentDisposition(
      getHeader(headers, 'content-disposition'),
    )
    const filename =
      headerFilename.split(/[\\/]/).pop().trim() || fallbackCsvFilename(bomId)
    saveBlob(blob, filename)
    ElMessage.success('物料清单已导出')
  } catch (error) {
    ElMessage.error(await resolveErrorMessage(error, '导出 CSV 失败，请稍后重试'))
  } finally {
    exporting.value = false
  }
}

async function handleDeleteRecord(record) {
  const bomId = record.bom_id
  if (deletingId.value !== null) return
  try {
    await ElMessageBox.confirm(
      `确认删除 BOM 核算记录 #${bomId}？删除后不可恢复。`,
      '删除核算记录',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      },
    )
  } catch {
    return
  }

  deletingId.value = bomId
  try {
    await deleteBomRecord(bomId)
    if (result.value?.bom_id === bomId) {
      result.value = null
    }
    ElMessage.success(`BOM 记录 #${bomId} 已删除`)
    // 刷新当前页；若当前页已删空且不是第一页，自动回到上一页
    const refreshed = await loadHistory()
    if (refreshed && !history.value.length && historyPage.value > 1) {
      historyPage.value -= 1
      await loadHistory()
    }
  } catch (error) {
    ElMessage.error(await resolveErrorMessage(error, '删除 BOM 记录失败，请稍后重试'))
  } finally {
    deletingId.value = null
  }
}

onMounted(async () => {
  if (auth.canUseProjects) await loadProjects()
  await loadHistory()
})

onBeforeUnmount(() => {
  if (sourcePreview.value) URL.revokeObjectURL(sourcePreview.value)
})
</script>

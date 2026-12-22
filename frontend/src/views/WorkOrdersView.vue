<template>
  <AppShell fluid>
    <div class="orders-page">
      <header class="orders-head">
        <div>
          <p class="eyebrow mono">WORKSHOP / ORDERS</p>
          <h1>车间工单</h1>
          <p class="page-meta mono">
            TOTAL {{ String(total).padStart(2, '0') }} · PREVIEW · EDIT · DISPATCH · PDF
          </p>
        </div>
        <div class="orders-head-actions">
          <el-button :icon="Refresh" @click="loadOrders">刷新</el-button>
          <el-button type="primary" :icon="Plus" @click="openCreate">新建 / 下发工单</el-button>
        </div>
      </header>

      <div class="orders-filter">
        <div class="status-tabs">
          <button
            type="button"
            class="status-tab"
            :class="{ active: !statusFilter }"
            @click="setStatus('')"
          >
            全部
          </button>
          <button
            v-for="option in statusOptions"
            :key="option.value"
            type="button"
            class="status-tab"
            :class="{ active: statusFilter === option.value }"
            @click="setStatus(option.value)"
          >
            {{ option.label }}
          </button>
        </div>

        <div class="orders-search">
          <el-input
            v-model="workshopFilter"
            size="small"
            class="filter-input"
            placeholder="车间"
            clearable
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-input
            v-model="keyword"
            size="small"
            class="filter-input wide"
            placeholder="工单号 / 款式 / 负责人"
            clearable
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-button size="small" :icon="Search" @click="handleSearch">检索</el-button>
        </div>
      </div>

      <div class="orders-table-card">
        <el-table v-loading="loading" :data="orders" size="small" border>
          <el-table-column prop="order_no" label="工单号" width="155" />
          <el-table-column prop="title" label="款式 / 标题" min-width="180" show-overflow-tooltip />
          <el-table-column label="数量" width="78">
            <template #default="{ row }">{{ row.quantity }} 双</template>
          </el-table-column>
          <el-table-column prop="workshop" label="车间" width="120" show-overflow-tooltip />
          <el-table-column label="优先级" width="86">
            <template #default="{ row }">
              <el-tag size="small" effect="plain" :type="priorityMeta(row.priority).type">
                {{ priorityMeta(row.priority).label }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="assignee" label="负责人" width="96" show-overflow-tooltip />
          <el-table-column label="交期" width="110">
            <template #default="{ row }">{{ row.due_date || '—' }}</template>
          </el-table-column>
          <el-table-column label="状态" width="96">
            <template #default="{ row }">
              <el-tag size="small" :type="statusMeta(row.status).type">
                {{ statusMeta(row.status).label }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="更新时间" width="145">
            <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="210" fixed="right">
            <template #default="{ row }">
              <el-button link size="small" @click="openDetail(row)">预览</el-button>
              <el-button link size="small" @click="openEdit(row)">编辑</el-button>
              <el-button link size="small" @click="downloadOrderPdf(row)">工单PDF</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div v-if="!loading && !orders.length" class="orders-empty">
          <p class="state-code mono">ORDERS / EMPTY</p>
          <h3>暂无工单</h3>
          <p>创建并下发第一张车间工单。</p>
          <el-button type="primary" :icon="Plus" @click="openCreate">新建工单</el-button>
        </div>

        <div v-if="total > pageSize" class="orders-pager">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="page"
            :page-size="pageSize"
            :total="total"
            @current-change="handlePageChange"
          />
        </div>
      </div>

      <!-- 新建 / 编辑工单 -->
      <el-dialog
        v-model="formVisible"
        class="industrial-dialog order-form-dialog"
        :title="formMode === 'create' ? '新建并下发工单' : '编辑工单'"
        width="760px"
        :close-on-click-modal="false"
        @closed="resetForm"
      >
        <el-form ref="formRef" :model="form" :rules="formRules" label-position="top">
          <div class="order-form-grid">
            <el-form-item label="款式 / 工单标题" prop="title" class="span-2">
              <el-input v-model="form.title" maxlength="120" show-word-limit placeholder="例如：春季网布跑鞋" />
            </el-form-item>
            <el-form-item label="生产数量（双）" prop="quantity">
              <el-input-number v-model="form.quantity" :min="1" :max="1000000" controls-position="right" style="width: 100%" />
            </el-form-item>
            <el-form-item label="生产车间">
              <el-input v-model="form.workshop" maxlength="80" placeholder="如：成型一车间" />
            </el-form-item>
            <el-form-item label="优先级">
              <el-select v-model="form.priority" style="width: 100%">
                <el-option
                  v-for="option in priorityOptions"
                  :key="option.value"
                  :label="option.label"
                  :value="option.value"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="负责人">
              <el-input v-model="form.assignee" maxlength="60" placeholder="负责人姓名" />
            </el-form-item>
            <el-form-item label="交货日期">
              <el-date-picker
                v-model="form.due_date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择交期"
                style="width: 100%"
              />
            </el-form-item>
            <el-form-item v-if="auth.canUseProjects" label="关联项目">
              <el-select v-model="form.project_id" clearable filterable placeholder="可选" style="width: 100%">
                <el-option
                  v-for="project in projects"
                  :key="project.id"
                  :label="`${padId(project.id)} · ${project.name}`"
                  :value="project.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="关联 BOM">
              <el-select v-model="form.bom_id" clearable filterable placeholder="可选" style="width: 100%">
                <el-option
                  v-for="bom in bomOptions"
                  :key="bom.bom_id"
                  :label="`BOM #${bom.bom_id} · ${formatDecimal(bom.fabric_length_m, 3)} m · ¥${formatDecimal(bom.total_cost, 2)}`"
                  :value="bom.bom_id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="生产说明 / 备注" class="span-2">
              <el-input
                v-model="form.remark"
                type="textarea"
                :rows="3"
                maxlength="2000"
                show-word-limit
                placeholder="车线、冲孔、包装等生产要求"
              />
            </el-form-item>
          </div>
        </el-form>

        <template #footer>
          <el-button @click="formVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="submitForm">
            {{ formMode === 'create' ? '下发工单' : '保存修改' }}
          </el-button>
        </template>
      </el-dialog>

      <!-- 工单预览 -->
      <el-drawer v-model="detailVisible" size="560px" :with-header="false">
        <div v-if="detailOrder" class="order-detail">
          <header class="detail-head">
            <div>
              <p class="eyebrow mono">WORK ORDER / {{ detailOrder.order_no }}</p>
              <h2>{{ detailOrder.title }}</h2>
              <div class="detail-tags">
                <el-tag :type="statusMeta(detailOrder.status).type">
                  {{ statusMeta(detailOrder.status).label }}
                </el-tag>
                <el-tag effect="plain" :type="priorityMeta(detailOrder.priority).type">
                  {{ priorityMeta(detailOrder.priority).label }}
                </el-tag>
                <span class="mono">{{ detailOrder.quantity }} 双</span>
              </div>
            </div>
            <el-button text :icon="Close" @click="detailVisible = false" />
          </header>

          <section class="detail-section">
            <div class="info-grid">
              <div>
                <span class="mono">车间</span>
                <strong>{{ detailOrder.workshop || '—' }}</strong>
              </div>
              <div>
                <span class="mono">负责人</span>
                <strong>{{ detailOrder.assignee || '—' }}</strong>
              </div>
              <div>
                <span class="mono">交货日期</span>
                <strong>{{ detailOrder.due_date || '—' }}</strong>
              </div>
              <div>
                <span class="mono">创建时间</span>
                <strong>{{ formatDateTime(detailOrder.created_at) }}</strong>
              </div>
              <div>
                <span class="mono">状态更新时间</span>
                <strong>{{ formatDateTime(detailOrder.status_updated_at) }}</strong>
              </div>
              <div>
                <span class="mono">关联项目</span>
                <strong>{{ detailOrder.project_id ? padId(detailOrder.project_id) : '—' }}</strong>
              </div>
              <div>
                <span class="mono">关联 BOM</span>
                <strong>{{ detailOrder.bom_id ? `#${detailOrder.bom_id}` : '—' }}</strong>
              </div>
            </div>
          </section>

          <section class="detail-section">
            <h3 class="mono">REMARK / 生产说明</h3>
            <p class="detail-remark">{{ detailOrder.remark || '无' }}</p>
          </section>

          <section class="detail-section">
            <h3 class="mono">STATUS / 状态流转</h3>
            <div class="status-actions">
              <el-button
                v-if="canStart"
                size="small"
                type="primary"
                :disabled="statusUpdating"
                @click="changeStatus('in_progress')"
              >
                开始生产
              </el-button>
              <el-button
                v-if="canComplete"
                size="small"
                type="success"
                :disabled="statusUpdating"
                @click="changeStatus('completed')"
              >
                标记完成
              </el-button>
              <el-button
                v-if="canCancel"
                size="small"
                type="danger"
                plain
                :disabled="statusUpdating"
                @click="changeStatus('cancelled')"
              >
                取消工单
              </el-button>
              <el-button
                v-if="canReset"
                size="small"
                :disabled="statusUpdating"
                @click="changeStatus('pending')"
              >
                恢复待生产
              </el-button>
            </div>
            <p class="detail-hint mono">
              当前：{{ statusMeta(detailOrder.status).label }} · 最近变更
              {{ formatDateTime(detailOrder.status_updated_at) }}
            </p>
          </section>

          <section class="detail-section audit-section" aria-labelledby="order-audit-title">
            <div class="audit-head">
              <h3 id="order-audit-title" class="mono">AUDIT / 操作记录</h3>
              <el-button
                v-if="!eventsError"
                link
                size="small"
                class="audit-refresh"
                :loading="eventsLoading"
                @click="loadEvents(detailOrder.id)"
              >
                刷新记录
              </el-button>
            </div>

            <div v-if="eventsLoading && !events.length" class="audit-state" role="status">
              <span class="mono">LOADING / 加载操作记录…</span>
            </div>

            <div v-else-if="eventsError" class="audit-state audit-error" role="alert">
              <p class="state-code mono">AUDIT / UNAVAILABLE</p>
              <strong>操作记录加载失败</strong>
              <span>{{ eventsError }}</span>
              <el-button
                size="small"
                :loading="eventsLoading"
                @click="loadEvents(detailOrder.id)"
              >
                重试
              </el-button>
            </div>

            <div v-else-if="!events.length" class="audit-state audit-empty">
              <p class="state-code mono">AUDIT / EMPTY</p>
              <strong>暂无操作记录</strong>
              <span>旧工单或尚未产生记录，后续创建、编辑与状态流转会自动留痕。</span>
            </div>

            <ol v-else class="audit-timeline" aria-label="工单操作记录">
              <li
                v-for="event in events"
                :key="event.id"
                class="audit-item"
                :class="`is-${event.action}`"
              >
                <span class="audit-node" aria-hidden="true"></span>
                <div class="audit-card">
                  <div class="audit-row">
                    <span class="audit-action">{{ eventActionMeta(event.action).label }}</span>
                    <time class="audit-time mono" :datetime="event.created_at">
                      {{ formatDateTime(event.created_at) }}
                    </time>
                  </div>
                  <div class="audit-operator">
                    <span class="audit-operator-label mono">OPERATOR</span>
                    <span>{{ event.operator_name || '未知操作人' }}</span>
                  </div>
                  <div v-if="event.from_status || event.to_status" class="audit-status">
                    <template v-if="event.from_status">
                      <el-tag
                        size="small"
                        effect="plain"
                        :type="statusMeta(event.from_status).type"
                      >
                        {{ statusMeta(event.from_status).label }}
                      </el-tag>
                      <span v-if="event.to_status" class="audit-arrow" aria-hidden="true">→</span>
                    </template>
                    <el-tag
                      v-if="event.to_status"
                      size="small"
                      :type="statusMeta(event.to_status).type"
                    >
                      {{ statusMeta(event.to_status).label }}
                    </el-tag>
                  </div>
                  <p v-if="event.detail" class="audit-detail">{{ event.detail }}</p>
                </div>
              </li>
            </ol>
          </section>

          <section class="detail-section">
            <h3 class="mono">EXPORT / 导出</h3>
            <div class="export-actions">
              <el-button :icon="Download" @click="downloadOrderPdf(detailOrder)">导出工单 PDF</el-button>
              <el-button :icon="Printer" @click="exportProcessPdf">导出工艺 PDF</el-button>
              <el-button @click="openEdit(detailOrder)">编辑工单</el-button>
            </div>
            <p class="detail-hint">工艺 PDF 通过浏览器打印窗口导出，可选择「另存为 PDF」。</p>
          </section>
        </div>
      </el-drawer>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Close, Download, Plus, Printer, Refresh, Search } from '@element-plus/icons-vue'
import AppShell from '../layouts/AppShell.vue'
import {
  createWorkOrder,
  fetchWorkOrderEvents,
  fetchWorkOrderPdf,
  fetchWorkOrders,
  updateWorkOrder,
  updateWorkOrderStatus,
} from '../api/workOrders'
import { fetchBomRecord, fetchBomRecords } from '../api/bom'
import { fetchProject, fetchProjects } from '../api/projects'
import {
  WORK_ORDER_PRIORITY,
  WORK_ORDER_PRIORITY_OPTIONS,
  WORK_ORDER_STATUS,
  WORK_ORDER_STATUS_OPTIONS,
} from '../data/workOrderMeta'
import { useAuthStore } from '../stores/auth'
import { formatDateTime, formatDecimal, padId } from '../utils/format'
import '../styles/workOrders.css'

const auth = useAuthStore()

const loading = ref(false)
const orders = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const statusFilter = ref('')
const workshopFilter = ref('')
const keyword = ref('')
const statusOptions = WORK_ORDER_STATUS_OPTIONS
const priorityOptions = WORK_ORDER_PRIORITY_OPTIONS

const projects = ref([])
const bomOptions = ref([])

const formVisible = ref(false)
const formMode = ref('create')
const editingId = ref(null)
const formRef = ref(null)
const saving = ref(false)
const form = reactive({
  title: '',
  quantity: 100,
  workshop: '',
  priority: 'normal',
  assignee: '',
  due_date: '',
  project_id: null,
  bom_id: null,
  remark: '',
})
const formRules = {
  title: [{ required: true, message: '请输入款式 / 工单标题', trigger: 'blur' }],
  quantity: [{ required: true, message: '请输入生产数量', trigger: 'blur' }],
}

const detailVisible = ref(false)
const detailOrder = ref(null)
const statusUpdating = ref(false)
const events = ref([])
const eventsLoading = ref(false)
const eventsError = ref('')
let eventsRequestId = 0

const WORK_ORDER_EVENT_ACTIONS = {
  created: { label: '创建工单' },
  updated: { label: '编辑工单' },
  status_changed: { label: '状态流转' },
}

const canStart = computed(() => detailOrder.value?.status === 'pending')
const canComplete = computed(() => detailOrder.value?.status === 'in_progress')
const canCancel = computed(() =>
  ['pending', 'in_progress'].includes(detailOrder.value?.status),
)
const canReset = computed(() => detailOrder.value?.status === 'cancelled')

function statusMeta(value) {
  return WORK_ORDER_STATUS[value] || { label: value || '—', type: 'info' }
}

function priorityMeta(value) {
  return WORK_ORDER_PRIORITY[value] || { label: value || '—', type: 'info' }
}

function eventActionMeta(action) {
  return WORK_ORDER_EVENT_ACTIONS[action] || { label: action || '未知操作' }
}

function resetEvents() {
  eventsRequestId += 1
  events.value = []
  eventsError.value = ''
  eventsLoading.value = false
}

// 拉取工单操作记录：失败只影响时间线区域，不向上抛出，避免阻断工单主流程
async function loadEvents(orderId) {
  if (!orderId) return
  const requestId = ++eventsRequestId
  eventsLoading.value = true
  eventsError.value = ''
  try {
    const data = await fetchWorkOrderEvents(orderId)
    if (requestId !== eventsRequestId) return
    events.value = Array.isArray(data) ? data : data?.items || []
  } catch {
    if (requestId !== eventsRequestId) return
    events.value = []
    eventsError.value = '操作记录暂时无法加载，不影响工单的查看、编辑与状态流转。'
    ElMessage.warning('操作记录加载失败，已跳过本次刷新')
  } finally {
    if (requestId === eventsRequestId) eventsLoading.value = false
  }
}

function showDetail(order) {
  resetEvents()
  detailOrder.value = order
  detailVisible.value = true
  loadEvents(order.id)
}

async function loadOrders() {
  loading.value = true
  try {
    const data = await fetchWorkOrders({
      status: statusFilter.value || undefined,
      workshop: workshopFilter.value.trim() || undefined,
      keyword: keyword.value.trim() || undefined,
      page: page.value,
      page_size: pageSize.value,
    })
    orders.value = data.items || []
    total.value = data.total || 0
    if (detailOrder.value) {
      const fresh = orders.value.find((item) => item.id === detailOrder.value.id)
      if (fresh) detailOrder.value = fresh
    }
  } catch {
    orders.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

async function loadReferenceData() {
  try {
    const data = await fetchBomRecords({ page: 1, page_size: 100 })
    bomOptions.value = data.items || []
  } catch {
    bomOptions.value = []
  }
  if (auth.canUseProjects) {
    try {
      const data = await fetchProjects({ page: 1, page_size: 100 })
      projects.value = data.items || []
    } catch {
      projects.value = []
    }
  }
}

function handleSearch() {
  page.value = 1
  loadOrders()
}

function handlePageChange(nextPage) {
  page.value = nextPage
  loadOrders()
}

function setStatus(value) {
  statusFilter.value = value
  page.value = 1
  loadOrders()
}

function resetForm() {
  form.title = ''
  form.quantity = 100
  form.workshop = ''
  form.priority = 'normal'
  form.assignee = ''
  form.due_date = ''
  form.project_id = null
  form.bom_id = null
  form.remark = ''
  formRef.value?.clearValidate()
}

async function openCreate() {
  formMode.value = 'create'
  editingId.value = null
  resetForm()
  formVisible.value = true
  await nextTick()
  formRef.value?.clearValidate()
}

async function openEdit(order) {
  formMode.value = 'edit'
  editingId.value = order.id
  Object.assign(form, {
    title: order.title || '',
    quantity: order.quantity || 1,
    workshop: order.workshop || '',
    priority: order.priority || 'normal',
    assignee: order.assignee || '',
    due_date: order.due_date || '',
    project_id: order.project_id ?? null,
    bom_id: order.bom_id ?? null,
    remark: order.remark || '',
  })
  formVisible.value = true
  await nextTick()
  formRef.value?.clearValidate()
}

async function submitForm() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  const payload = {
    title: form.title.trim(),
    quantity: Number(form.quantity),
    workshop: form.workshop.trim(),
    priority: form.priority,
    assignee: form.assignee.trim(),
    due_date: form.due_date || null,
    remark: form.remark.trim(),
    bom_id: form.bom_id ?? null,
  }
  if (auth.canUseProjects) {
    payload.project_id = form.project_id ?? null
  }

  if (formMode.value === 'create') {
    try {
      await ElMessageBox.confirm(`确认下发工单「${payload.title}」到车间？`, '下发工单', {
        confirmButtonText: '下发',
        cancelButtonText: '取消',
        type: 'warning',
      })
    } catch {
      return
    }

    saving.value = true
    try {
      const created = await createWorkOrder({ ...payload, status: 'pending' })
      ElMessage.success(`工单已下发：${created.order_no}`)
      formVisible.value = false
      page.value = 1
      showDetail(created)
      await loadOrders()
    } catch {
      // 统一错误提示
    } finally {
      saving.value = false
    }
    return
  }

  if (!editingId.value) return
  saving.value = true
  try {
    const updated = await updateWorkOrder(editingId.value, payload)
    ElMessage.success('工单已更新')
    formVisible.value = false
    if (detailOrder.value?.id !== updated.id) resetEvents()
    detailOrder.value = updated
    await Promise.all([loadOrders(), loadEvents(updated.id)])
  } catch {
    // 统一错误提示
  } finally {
    saving.value = false
  }
}

function openDetail(order) {
  showDetail(order)
}

async function changeStatus(status) {
  if (!detailOrder.value) return
  const meta = statusMeta(status)

  if (status === 'cancelled') {
    try {
      await ElMessageBox.confirm(
        `确认取消工单 ${detailOrder.value.order_no}？`,
        '取消工单',
        {
          confirmButtonText: '取消工单',
          cancelButtonText: '返回',
          type: 'warning',
        },
      )
    } catch {
      return
    }
  }

  statusUpdating.value = true
  try {
    const updated = await updateWorkOrderStatus(detailOrder.value.id, status)
    detailOrder.value = updated
    ElMessage.success(`状态已更新为：${meta.label}`)
    await Promise.all([loadOrders(), loadEvents(updated.id)])
  } catch {
    // 统一错误提示
  } finally {
    statusUpdating.value = false
  }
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

async function downloadOrderPdf(order) {
  if (!order) return
  try {
    const { blob } = await fetchWorkOrderPdf(order.id)
    saveBlob(blob, `工单_${order.order_no || order.id}.pdf`)
    ElMessage.success('工单 PDF 已导出')
  } catch {
    // 统一错误提示
  }
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => {
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
    return map[char]
  })
}

function absoluteUrl(url) {
  if (!url) return ''
  if (/^(https?:|data:)/.test(url)) return url
  return `${window.location.origin}${url}`
}

function buildProcessHtml(order, bom, craft) {
  const statusLabel = statusMeta(order.status).label
  const priorityLabel = priorityMeta(order.priority).label
  const pieces = craft?.pieces?.length ? craft.pieces : bom?.pieces || []
  const pieceRows = pieces
    .map(
      (piece) => `<tr>
        <td>${escapeHtml(piece.name)}</td>
        <td>${escapeHtml(piece.material || '面料')}</td>
        <td>${formatDecimal(piece.area_mm2, 2)}</td>
        <td>${formatDecimal(piece.area_m2, 4)}</td>
        <td>${formatDecimal(piece.perimeter_mm, 2)}</td>
      </tr>`,
    )
    .join('')
  const bomRows = (bom?.items || [])
    .map(
      (item) => `<tr>
        <td>${escapeHtml(item.category)}</td>
        <td>${escapeHtml(item.name)}</td>
        <td>${escapeHtml(item.spec)}</td>
        <td>${formatDecimal(item.quantity, 3)} ${escapeHtml(item.unit)}</td>
        <td>¥${formatDecimal(item.amount, 2)}</td>
        <td>${escapeHtml(item.remark)}</td>
      </tr>`,
    )
    .join('')

  const craftStats = craft
    ? `${craft.summary?.piece_count ?? pieces.length} 裁片 / ${craft.summary?.stitch_count ?? 0} 车线 / ${craft.summary?.hole_count ?? 0} 冲孔`
    : ''
  const annotated = craft?.annotated_image_url
    ? `<img src="${escapeHtml(absoluteUrl(craft.annotated_image_url))}" alt="工艺解析标注图" />`
    : ''
  const craftText = craft?.craft_text
    ? `<div class="craft-text">${escapeHtml(craft.craft_text)}</div>`
    : ''
  const craftNote = craft
    ? ''
    : `<p class="muted">未获取到项目工艺解析结果${bom ? '，以下裁片面积来自 BOM 记录' : ''}。</p>`
  const bomNote = bom ? '' : '<p class="muted">未关联 BOM 记录。</p>'

  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>工艺单_${escapeHtml(order.order_no)}</title>
<style>
  @page { size: A4; margin: 14mm; }
  * { box-sizing: border-box; }
  body { font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif; color: #111; font-size: 12px; line-height: 1.6; margin: 0; }
  h1 { margin: 0 0 4px; font-size: 22px; }
  .meta { margin: 0 0 16px; color: #666; font-size: 10px; letter-spacing: 1px; }
  h2 { margin: 18px 0 8px; padding-left: 8px; border-left: 3px solid #ff5a1f; font-size: 14px; }
  table { width: 100%; border-collapse: collapse; margin-bottom: 8px; }
  th, td { border: 1px solid #bbb; padding: 6px 8px; font-size: 11px; text-align: left; vertical-align: top; }
  th { background: #f2f2f2; }
  .info td:nth-child(odd) { width: 15%; background: #fafafa; color: #555; }
  .stats { display: flex; gap: 18px; margin: 8px 0; padding: 8px 10px; border: 1px solid #ddd; background: #fafafa; font-size: 11px; }
  .craft-text { white-space: pre-wrap; border: 1px solid #ddd; background: #fafafa; padding: 10px; font-size: 11px; }
  img { max-width: 100%; max-height: 300px; object-fit: contain; margin: 8px 0; border: 1px solid #ddd; }
  .muted { color: #888; font-size: 11px; }
  .sign { display: flex; justify-content: space-between; margin-top: 30px; font-size: 11px; }
  .footer { margin-top: 14px; color: #888; font-size: 9px; }
</style>
</head>
<body>
  <h1>鞋绘智搭 · 生产工艺单</h1>
  <p class="meta">PROCESS SHEET / ${escapeHtml(order.order_no)}</p>

  <table class="info">
    <tr><td>工单号</td><td>${escapeHtml(order.order_no)}</td><td>状态</td><td>${escapeHtml(statusLabel)}</td></tr>
    <tr><td>款式</td><td>${escapeHtml(order.title)}</td><td>优先级</td><td>${escapeHtml(priorityLabel)}</td></tr>
    <tr><td>数量</td><td>${escapeHtml(order.quantity)} 双</td><td>车间</td><td>${escapeHtml(order.workshop || '—')}</td></tr>
    <tr><td>负责人</td><td>${escapeHtml(order.assignee || '—')}</td><td>交货日期</td><td>${escapeHtml(order.due_date || '—')}</td></tr>
    <tr><td>关联项目</td><td>${order.project_id ? `#${order.project_id}` : '—'}</td><td>关联 BOM</td><td>${order.bom_id ? `#${order.bom_id}` : '—'}</td></tr>
    <tr><td>创建时间</td><td>${escapeHtml(formatDateTime(order.created_at))}</td><td>状态更新</td><td>${escapeHtml(formatDateTime(order.status_updated_at))}</td></tr>
  </table>

  <h2>工艺解析</h2>
  ${craftNote}
  ${craftStats ? `<div class="stats">${escapeHtml(craftStats)}</div>` : ''}
  ${annotated}
  ${pieceRows ? `<table><thead><tr><th>裁片</th><th>物料</th><th>面积 mm²</th><th>面积 m²</th><th>周长 mm</th></tr></thead><tbody>${pieceRows}</tbody></table>` : ''}
  ${craftText}

  <h2>物料清单</h2>
  ${bomNote}
  ${bomRows ? `<table><thead><tr><th>类别</th><th>名称</th><th>规格</th><th>用量</th><th>金额</th><th>备注</th></tr></thead><tbody>${bomRows}</tbody></table>` : ''}

  <h2>生产说明</h2>
  <p>${escapeHtml(order.remark || '无')}</p>

  <div class="sign">
    <span>制单人：____________</span>
    <span>审核：____________</span>
    <span>车间签收：____________</span>
  </div>
  <p class="footer">生成时间：${new Date().toLocaleString('zh-CN')}</p>
</body>
</html>`
}

async function exportProcessPdf() {
  const order = detailOrder.value
  if (!order) return

  // 必须在用户点击的同步阶段打开窗口，避免被浏览器拦截
  const printWindow = window.open('', '_blank')
  if (!printWindow) {
    ElMessage.error('浏览器阻止了打印窗口，请允许弹窗后重试')
    return
  }
  printWindow.document.write(
    '<html><head><meta charset="utf-8"><title>工艺单</title></head><body style="font-family:sans-serif;padding:24px;color:#666">正在准备工艺单…</body></html>',
  )
  printWindow.document.close()

  let bom = null
  let project = null
  if (order.bom_id) {
    try {
      bom = await fetchBomRecord(order.bom_id)
    } catch {
      bom = null
    }
  }
  if (auth.canUseProjects && order.project_id) {
    try {
      project = await fetchProject(order.project_id)
    } catch {
      project = null
    }
  }

  const html = buildProcessHtml(order, bom, project?.craft_result || null)
  printWindow.document.open()
  printWindow.document.write(html)
  printWindow.document.close()
  printWindow.setTimeout(() => {
    printWindow.focus()
    printWindow.print()
  }, 600)
}

onMounted(async () => {
  await Promise.all([loadOrders(), loadReferenceData()])
})
</script>

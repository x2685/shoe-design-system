<template>
  <div
    ref="containerRef"
    class="canvas-stage"
    v-loading="busy"
    element-loading-text="处理中…"
    element-loading-background="rgba(242, 243, 245, 0.72)"
  >
    <div
      v-if="stage"
      ref="artboardRef"
      class="artboard"
      :class="{ 'is-marker': tool === 'marker', 'is-busy': busy }"
      :style="{
        left: `${stage.left}px`,
        top: `${stage.top}px`,
        width: `${stage.width}px`,
        height: `${stage.height}px`,
      }"
      @pointerdown="onArtboardPointerDown"
      @pointermove="onArtboardPointerMove"
      @pointerup="onArtboardPointerUp"
      @pointercancel="onArtboardPointerUp"
    >
      <img class="base-image" :src="imageUrl" alt="鞋面草图" draggable="false" />

      <!-- 局部重绘图层 -->
      <img
        v-for="(op, index) in repaintOps"
        :key="`repaint-${index}`"
        class="repaint-layer"
        :src="op.image_url"
        :style="{
          left: `${op.x * 100}%`,
          top: `${op.y * 100}%`,
          width: `${op.w * 100}%`,
          height: `${op.h * 100}%`,
        }"
        :title="op.instruction || '局部重绘'"
        draggable="false"
      />

      <!-- 当前框选区域 -->
      <div
        v-if="selectionBox"
        class="selection-box"
        :style="{
          left: `${selectionBox.x * 100}%`,
          top: `${selectionBox.y * 100}%`,
          width: `${selectionBox.w * 100}%`,
          height: `${selectionBox.h * 100}%`,
        }"
      >
        <span class="selection-label mono">{{ selectionLabel }}</span>
      </div>

      <!-- 可拖拽工艺标记 -->
      <div
        v-for="marker in markers"
        :key="marker.id"
        class="marker"
        :style="{ left: `${marker.x * 100}%`, top: `${marker.y * 100}%` }"
        title="拖动调整位置，双击删除"
        @pointerdown.stop.prevent="startMarkerDrag($event, marker.id)"
        @dblclick.stop="emit('remove-marker', marker.id)"
      >
        <span class="marker-dot"></span>
        <span class="marker-label">{{ marker.label }}</span>
      </div>
    </div>

    <div v-else-if="!imageUrl" class="canvas-empty grid-surface">
      <p class="state-code mono">CANVAS / EMPTY</p>
      <h3>等待鞋面草图</h3>
      <p>在左侧输入描述生成鞋面，或上传参考图进行图生图。</p>
    </div>

    <div v-else-if="loadFailed" class="canvas-empty grid-surface">
      <p class="state-code mono">IMAGE / ERROR</p>
      <h3>图片加载失败</h3>
      <p>请重新生成鞋面，或检查静态资源代理是否正常。</p>
    </div>

    <div v-else class="canvas-loading mono">LOADING IMAGE…</div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { composeCanvas, loadImage } from '../../utils/canvas'

const props = defineProps({
  imageUrl: { type: String, default: '' },
  repaintOps: { type: Array, default: () => [] },
  markers: { type: Array, default: () => [] },
  selection: { type: Object, default: null },
  tool: { type: String, default: 'select' },
  busy: { type: Boolean, default: false },
})

const emit = defineEmits([
  'update:markers',
  'update:selection',
  'add-marker',
  'remove-marker',
  'artboard-ready',
  'image-error',
])

const containerRef = ref(null)
const artboardRef = ref(null)
const containerSize = reactive({ width: 0, height: 0 })
const natural = reactive({ width: 0, height: 0 })
const loadFailed = ref(false)

let resizeObserver = null
let selectionStart = null
let selectionPointerId = null

const clamp01 = (value) => Math.min(1, Math.max(0, value))

// 计算画布在容器内的等比缩放与居中位置
const stage = computed(() => {
  if (!props.imageUrl || !natural.width || !natural.height) return null
  if (!containerSize.width || !containerSize.height) return null
  const scale = Math.min(
    containerSize.width / natural.width,
    containerSize.height / natural.height,
  ) * 0.94
  const width = Math.max(1, natural.width * scale)
  const height = Math.max(1, natural.height * scale)
  return {
    width,
    height,
    left: (containerSize.width - width) / 2,
    top: (containerSize.height - height) / 2,
  }
})

const selectionBox = computed(() => {
  const value = props.selection
  if (!value || value.w < 0.002 || value.h < 0.002) return null
  return value
})

const selectionLabel = computed(() => {
  if (!props.selection) return ''
  return `${Math.round(props.selection.w * 100)} × ${Math.round(props.selection.h * 100)}%`
})

function setupResizeObserver() {
  if (!containerRef.value) return
  resizeObserver = new ResizeObserver((entries) => {
    const rect = entries[0]?.contentRect
    if (!rect) return
    containerSize.width = rect.width
    containerSize.height = rect.height
  })
  resizeObserver.observe(containerRef.value)
}

// 载入基础图，读取真实尺寸用于自适应布局
watch(
  () => props.imageUrl,
  async (url) => {
    loadFailed.value = false
    natural.width = 0
    natural.height = 0
    if (!url) return
    try {
      const image = await loadImage(url)
      natural.width = image.naturalWidth
      natural.height = image.naturalHeight
      emit('artboard-ready', {
        width: image.naturalWidth,
        height: image.naturalHeight,
      })
    } catch {
      loadFailed.value = true
      emit('image-error')
    }
  },
  { immediate: true },
)

function pointFromEvent(event) {
  const rect = artboardRef.value.getBoundingClientRect()
  return {
    x: clamp01((event.clientX - rect.left) / rect.width),
    y: clamp01((event.clientY - rect.top) / rect.height),
  }
}

function onArtboardPointerDown(event) {
  if (!props.imageUrl || props.busy) return
  if (event.button !== undefined && event.button !== 0) return

  const point = pointFromEvent(event)

  // 标记工具：点击画布新增标记
  if (props.tool === 'marker') {
    emit('add-marker', point)
    return
  }

  // 框选工具：拖拽产生局部重绘选区
  selectionStart = point
  selectionPointerId = event.pointerId
  emit('update:selection', { x: point.x, y: point.y, w: 0, h: 0 })
  artboardRef.value?.setPointerCapture?.(event.pointerId)
}

function onArtboardPointerMove(event) {
  if (!selectionStart) return
  const point = pointFromEvent(event)
  const x = Math.min(selectionStart.x, point.x)
  const y = Math.min(selectionStart.y, point.y)
  const w = Math.abs(point.x - selectionStart.x)
  const h = Math.abs(point.y - selectionStart.y)
  emit('update:selection', { x, y, w, h })
}

function onArtboardPointerUp() {
  if (!selectionStart) return

  const current = props.selection
  if (!current || current.w < 0.01 || current.h < 0.01) {
    emit('update:selection', null)
  }

  selectionStart = null
  if (selectionPointerId != null && artboardRef.value?.releasePointerCapture) {
    try {
      artboardRef.value.releasePointerCapture(selectionPointerId)
    } catch {
      // 指针已被释放时忽略
    }
  }
  selectionPointerId = null
}

// 标记拖拽：使用 window 事件保证拖出元素后仍可继续
function startMarkerDrag(event, id) {
  if (props.busy || !artboardRef.value) return
  const rect = artboardRef.value.getBoundingClientRect()

  const move = (moveEvent) => {
    const x = clamp01((moveEvent.clientX - rect.left) / rect.width)
    const y = clamp01((moveEvent.clientY - rect.top) / rect.height)
    emit(
      'update:markers',
      props.markers.map((marker) => (marker.id === id ? { ...marker, x, y } : marker)),
    )
  }

  const up = () => {
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
    window.removeEventListener('pointercancel', up)
  }

  window.addEventListener('pointermove', move)
  window.addEventListener('pointerup', up)
  window.addEventListener('pointercancel', up)
}

// 合成整张画布 / 裁剪选区，供解析与局部重绘使用
async function exportComposedCanvas(options = {}) {
  if (!props.imageUrl) throw new Error('画布为空')
  return composeCanvas({
    baseUrl: props.imageUrl,
    overlays: props.repaintOps,
    ...options,
  })
}

async function exportSelectionCanvas(selection) {
  if (!props.imageUrl) throw new Error('画布为空')
  if (!selection) throw new Error('请先框选重绘区域')
  return composeCanvas({
    baseUrl: props.imageUrl,
    overlays: props.repaintOps,
    crop: selection,
    maxSide: 1200,
  })
}

defineExpose({ exportComposedCanvas, exportSelectionCanvas })

onMounted(setupResizeObserver)
onBeforeUnmount(() => {
  resizeObserver?.disconnect()
})
</script>

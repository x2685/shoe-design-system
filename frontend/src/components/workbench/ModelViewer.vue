<template>
  <div class="model-viewer">
    <header class="mv-head">
      <div class="mv-head-copy">
        <span class="mv-eyebrow mono">3D / 360° PREVIEW</span>
        <h2>
          {{ currentModel.name }}
          <span class="mv-index mono">
            {{ String(currentModelIndex + 1).padStart(2, '0') }} /
            {{ String(models.length).padStart(2, '0') }}
          </span>
        </h2>
        <p class="mv-credit mono">
          {{ currentModel.subtitle }} · {{ currentModel.credit }}
        </p>
      </div>

      <div class="mv-controls">
        <button
          type="button"
          class="mv-control"
          :class="{ active: autoRotate }"
          :aria-pressed="autoRotate"
          @click="toggleAutoRotate"
        >
          <span class="mv-dot" aria-hidden="true" />
          自动旋转
        </button>
        <button type="button" class="mv-control" @click="resetView">
          重置视角
        </button>
      </div>
    </header>

    <div class="mv-models" role="tablist" aria-label="选择 3D 鞋款">
      <button
        v-for="(model, index) in models"
        :key="model.id"
        type="button"
        role="tab"
        class="mv-model"
        :class="{ active: model.id === currentModelId }"
        :aria-selected="model.id === currentModelId"
        @click="selectModel(model.id)"
      >
        <span class="mv-model-code mono">{{ String(index + 1).padStart(2, '0') }}</span>
        <span class="mv-model-name">{{ model.name }}</span>
        <span class="mv-model-sub mono">{{ model.subtitle }}</span>
      </button>
    </div>

    <div class="mv-stage-wrap">
      <div
        ref="hostRef"
        class="mv-stage"
        role="img"
        aria-label="360 度可旋转的 3D 鞋款预览：拖动旋转，滚轮缩放"
      />

      <div v-if="loading" class="mv-state" role="status">
        <span class="mv-spinner" aria-hidden="true" />
        <strong class="mono">LOADING 3D</strong>
        <span>正在加载 {{ currentModel.name }}…</span>
      </div>

      <div v-else-if="error" class="mv-state mv-error" role="alert">
        <strong class="mono">3D PREVIEW UNAVAILABLE</strong>
        <span>{{ error }}</span>
        <button type="button" class="mv-retry" @click="retryLoad">重新加载</button>
      </div>

      <template v-else>
        <div v-if="currentVariants.length" class="mv-variants">
          <span class="mv-variants-label mono">COLORWAY / 配色</span>
          <button
            v-for="variant in currentVariants"
            :key="variant.id"
            type="button"
            class="mv-variant"
            :class="{ active: currentVariant === variant.id }"
            :aria-pressed="currentVariant === variant.id"
            @click="selectVariant(variant.id)"
          >
            {{ variant.label }}
          </button>
        </div>

        <div class="mv-orbit-badge mono" aria-hidden="true">
          <span class="mv-orbit-ring" />
          360°
        </div>
        <p class="mv-hint mono">拖动旋转 · 滚轮缩放</p>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ACESFilmicToneMapping,
  Box3,
  CircleGeometry,
  DirectionalLight,
  GridHelper,
  Group,
  HemisphereLight,
  MathUtils,
  Mesh,
  PCFSoftShadowMap,
  PMREMGenerator,
  PerspectiveCamera,
  Scene,
  ShadowMaterial,
  Vector3,
  WebGLRenderer,
} from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { SHOE_MODELS } from '../../data/shoeModels'
import '../../styles/modelViewer.css'

const props = defineProps({
  active: { type: Boolean, default: true },
})

const TARGET_MAX_DIM = 2.4
const models = SHOE_MODELS
const currentModelId = ref(models[0].id)
const currentVariant = ref(models[0].defaultVariant || '')
const autoRotate = ref(
  typeof window === 'undefined' ||
    !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
)
const loading = ref(true)
const error = ref('')
const hostRef = ref(null)

const currentModel = computed(
  () => models.find((model) => model.id === currentModelId.value) || models[0],
)
const currentModelIndex = computed(() =>
  Math.max(0, models.findIndex((model) => model.id === currentModelId.value)),
)
const currentVariants = computed(() => currentModel.value.variants || [])

const variantSelection = {
  [currentModelId.value]: currentVariant.value,
}

let renderer = null
let scene = null
let camera = null
let controls = null
let resizeObserver = null
let animationFrame = 0
let currentEntry = null
let loadToken = 0
let variantToken = 0
let disposed = false
let envTexture = null
const modelCache = new Map()

function setCanvasSize() {
  if (!renderer || !camera || !hostRef.value) return
  const width = hostRef.value.clientWidth
  const height = hostRef.value.clientHeight
  if (!width || !height) return
  renderer.setSize(width, height)
  camera.aspect = width / height
  camera.updateProjectionMatrix()
}

function startLoop() {
  if (animationFrame || !renderer || disposed) return
  const tick = () => {
    animationFrame = requestAnimationFrame(tick)
    controls?.update()
    renderer?.render(scene, camera)
  }
  tick()
}

function stopLoop() {
  if (animationFrame) {
    cancelAnimationFrame(animationFrame)
    animationFrame = 0
  }
}

function initScene() {
  if (!hostRef.value) return false
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true })
  } catch {
    loading.value = false
    error.value = '当前浏览器无法创建 WebGL 上下文，请更换浏览器或启用硬件加速。'
    return false
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = PCFSoftShadowMap
  renderer.toneMapping = ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.08
  renderer.domElement.setAttribute(
    'aria-label',
    '360 度可旋转的 3D 鞋款预览：拖动旋转，滚轮缩放',
  )
  hostRef.value.appendChild(renderer.domElement)

  scene = new Scene()
  camera = new PerspectiveCamera(36, 1, 0.05, 100)
  const pmrem = new PMREMGenerator(renderer)
  envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
  scene.environment = envTexture
  pmrem.dispose()

  const hemi = new HemisphereLight(0xd9e8ff, 0x141d28, 2.2)
  const key = new DirectionalLight(0xffffff, 3.2)
  key.position.set(4.5, 7, 5)
  key.castShadow = true
  key.shadow.mapSize.set(1024, 1024)
  key.shadow.camera.near = 1
  key.shadow.camera.far = 20
  key.shadow.camera.left = -5
  key.shadow.camera.right = 5
  key.shadow.camera.top = 5
  key.shadow.camera.bottom = -5
  key.shadow.bias = -0.0005
  key.shadow.camera.updateProjectionMatrix()
  const rim = new DirectionalLight(0x86b7ff, 2.0)
  rim.position.set(-4.5, 3, -4)
  const fill = new DirectionalLight(0xffb37a, 0.9)
  fill.position.set(1, 2, -6)
  scene.add(hemi, key, rim, fill)

  const floor = new Mesh(
    new CircleGeometry(4.6, 64),
    new ShadowMaterial({ color: 0x000000, opacity: 0.38 }),
  )
  floor.rotation.x = -Math.PI / 2
  floor.position.y = 0
  floor.receiveShadow = true
  scene.add(floor)

  const grid = new GridHelper(9, 18, 0x526a80, 0x263647)
  grid.position.y = 0.002
  grid.material.transparent = true
  grid.material.opacity = 0.38
  grid.material.depthWrite = false
  scene.add(grid)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.enablePan = false
  controls.rotateSpeed = 0.85
  controls.zoomSpeed = 0.8
  controls.minPolarAngle = Math.PI * 0.12
  controls.maxPolarAngle = Math.PI * 0.49
  controls.autoRotate = autoRotate.value
  controls.autoRotateSpeed = 1.3

  resizeObserver = new ResizeObserver(() => {
    if (props.active) setCanvasSize()
  })
  resizeObserver.observe(hostRef.value)
  setCanvasSize()
  return true
}

function buildEntry(modelId, gltf) {
  const root = gltf.scene
  root.updateMatrixWorld(true)
  const box = new Box3().setFromObject(root)
  if (box.isEmpty()) throw new Error('模型不包含可渲染的网格')

  const size = box.getSize(new Vector3())
  const center = box.getCenter(new Vector3())
  const maxDim = Math.max(size.x, size.y, size.z) || 1
  const scale = TARGET_MAX_DIM / maxDim

  root.traverse((object) => {
    if (!object.isMesh) return
    object.castShadow = true
    object.receiveShadow = true
  })

  const fitGroup = new Group()
  fitGroup.add(root)
  fitGroup.scale.setScalar(scale)
  const height = size.y * scale
  // 将模型居中到 X/Z 原点，并让底部落在 y = 0 的地面上。
  fitGroup.position.set(
    -center.x * scale,
    -center.y * scale + height / 2,
    -center.z * scale,
  )

  const group = new Group()
  group.add(fitGroup)
  group.visible = false
  scene.add(group)

  const variants = (
    gltf.userData.gltfExtensions?.['KHR_materials_variants']?.variants || []
  ).map((variant) => variant.name)

  return { modelId, gltf, group, height, variants }
}

async function applyVariant(entry, variantId) {
  const extension = entry.gltf.userData.gltfExtensions?.['KHR_materials_variants']
  if (!extension) return
  const variantIndex = extension.variants.findIndex(
    (variant) => variant.name.toLowerCase() === variantId.toLowerCase(),
  )
  if (variantIndex < 0) return

  const token = ++variantToken
  const pending = []
  entry.gltf.scene.traverse((object) => {
    if (!object.isMesh || !object.userData.gltfExtensions) return
    const meshVariantDef =
      object.userData.gltfExtensions['KHR_materials_variants']
    if (!meshVariantDef) return

    if (!object.userData.originalMaterial) {
      object.userData.originalMaterial = object.material
    }

    const mapping = meshVariantDef.mappings.find((item) =>
      item.variants.includes(variantIndex),
    )
    if (mapping) {
      pending.push(
        entry.gltf.parser
          .getDependency('material', mapping.material)
          .then((material) => ({ object, material })),
      )
    } else {
      pending.push(
        Promise.resolve({
          object,
          material: object.userData.originalMaterial,
        }),
      )
    }
  })

  const resolved = await Promise.all(pending)
  if (token !== variantToken) return
  for (const { object, material } of resolved) {
    object.material = material
    entry.gltf.parser.assignFinalMaterial(object)
  }
}

function frameModel(height) {
  if (!camera || !controls) return
  const modelHeight = Math.max(height || 1, 0.1)
  const radius = TARGET_MAX_DIM / 2
  const verticalHalf = MathUtils.degToRad(camera.fov / 2)
  const horizontalHalf = Math.atan(Math.tan(verticalHalf) * (camera.aspect || 1))
  const halfAngle = Math.min(verticalHalf, horizontalHalf)
  const distance = (radius / Math.sin(halfAngle)) * 1.16
  const target = new Vector3(0, modelHeight / 2, 0)
  const direction = new Vector3(1.05, 0.58, 1.4).normalize()

  camera.position.copy(target).add(direction.multiplyScalar(distance))
  camera.near = Math.max(distance * 0.03, 0.01)
  camera.far = Math.max(distance * 8, 10)
  camera.updateProjectionMatrix()

  controls.target.copy(target)
  controls.minDistance = distance * 0.42
  controls.maxDistance = distance * 2.4
  controls.update()
}

function selectVariant(variantId) {
  if (!currentModel.value.variants?.some((variant) => variant.id === variantId)) {
    return
  }
  currentVariant.value = variantId
  variantSelection[currentModelId.value] = variantId
  if (currentEntry) {
    applyVariant(currentEntry, variantId)
  }
}

async function loadModel(modelId, { force = false } = {}) {
  const model = models.find((item) => item.id === modelId)
  if (!model) return
  const token = ++loadToken
  error.value = ''

  if (force) {
    const cached = modelCache.get(modelId)
    if (cached) {
      disposeEntry(cached)
      modelCache.delete(modelId)
    }
    if (currentEntry?.modelId === modelId) currentEntry = null
  }

  for (const entry of modelCache.values()) entry.group.visible = false
  if (currentEntry) currentEntry.group.visible = false
  currentEntry = null

  if (!force && modelCache.has(modelId)) {
    const entry = modelCache.get(modelId)
    currentEntry = entry
    entry.group.visible = true
    loading.value = false
    if (entry.variants.length) {
      if (!entry.variants.includes(currentVariant.value)) {
        currentVariant.value = model.defaultVariant || entry.variants[0]
      }
      variantSelection[model.id] = currentVariant.value
      await applyVariant(entry, currentVariant.value)
      if (token !== loadToken) return
    }
    frameModel(entry.height)
    return
  }

  loading.value = true
  try {
    const loader = new GLTFLoader()
    const gltf = await loader.loadAsync(model.file)
    if (token !== loadToken) return

    const entry = buildEntry(modelId, gltf)
    modelCache.set(modelId, entry)
    currentEntry = entry
    entry.group.visible = true

    if (entry.variants.length) {
      if (!entry.variants.includes(currentVariant.value)) {
        currentVariant.value = model.defaultVariant || entry.variants[0]
      }
      variantSelection[model.id] = currentVariant.value
      await applyVariant(entry, currentVariant.value)
      if (token !== loadToken) return
    }

    loading.value = false
    frameModel(entry.height)
  } catch (cause) {
    if (token !== loadToken) return
    console.error('加载 3D 模型失败:', cause)
    loading.value = false
    currentEntry = null
    error.value = '3D 模型加载失败，请检查网络或模型资源后重试。'
  }
}

function selectModel(modelId) {
  if (modelId === currentModelId.value) return
  const model = models.find((item) => item.id === modelId)
  if (!model) return
  currentModelId.value = modelId
  currentVariant.value = model.variants?.length
    ? variantSelection[modelId] || model.defaultVariant || model.variants[0].id
    : ''
  loadModel(modelId)
}

function toggleAutoRotate() {
  autoRotate.value = !autoRotate.value
  if (controls) controls.autoRotate = autoRotate.value
}

function resetView() {
  if (currentEntry) frameModel(currentEntry.height)
}

function retryLoad() {
  loadModel(currentModelId.value, { force: true })
}

function disposeObject(root) {
  const textures = new Set()
  const materials = new Set()
  root.traverse((object) => {
    if (!object.isMesh) return
    object.geometry?.dispose()
    const objectMaterials = Array.isArray(object.material)
      ? object.material
      : [object.material]
    for (const material of objectMaterials) {
      if (!material) continue
      materials.add(material)
      for (const value of Object.values(material)) {
        if (value?.isTexture) textures.add(value)
      }
      if (material.map) textures.add(material.map)
    }
  })
  for (const material of materials) material.dispose?.()
  for (const texture of textures) texture.dispose?.()
}

function disposeEntry(entry) {
  if (!entry) return
  if (entry.group.parent) entry.group.parent.remove(entry.group)
  disposeObject(entry.group)
}

watch(
  () => props.active,
  (active) => {
    if (!renderer || !camera) return
    if (active) {
      setCanvasSize()
      startLoop()
    } else {
      stopLoop()
    }
  },
  { flush: 'post' },
)

onMounted(async () => {
  if (!initScene()) return
  if (props.active) startLoop()
  await loadModel(currentModelId.value)
})

onBeforeUnmount(() => {
  disposed = true
  stopLoop()
  resizeObserver?.disconnect()
  resizeObserver = null
  controls?.dispose()
  controls = null
  envTexture?.dispose()
  envTexture = null
  for (const entry of modelCache.values()) disposeEntry(entry)
  modelCache.clear()
  currentEntry = null
  if (renderer) {
    renderer.dispose()
    renderer.domElement.remove()
    renderer = null
  }
  scene = null
  camera = null
})
</script>

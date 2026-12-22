<template>
  <div class="home">
    <!-- 顶部浮动玻璃导航：距视口 10px，高 52px，圆角 18px -->
    <header class="home-nav glass">
      <div class="home-nav-brand">
        <span class="home-logo">鞋</span>
        <span class="home-brand-copy">
          <span class="home-brand-name">鞋绘智搭</span>
          <span class="home-brand-sub mono">SHOE DESIGN SYSTEM</span>
        </span>
      </div>

      <nav class="home-nav-links" aria-label="首页导航">
        <button
          v-for="item in navItems"
          :key="item.id"
          type="button"
          class="home-nav-pill"
          :class="{ active: activeSection === item.id }"
          @click="scrollTo(item.id)"
        >
          {{ item.label }}
        </button>
      </nav>

      <button type="button" class="home-login-pill" @click="handleAuth">登入注册</button>
    </header>

    <!-- 首屏轮播：照片 + 35% 黑色遮罩 + 白字 -->
    <section
      id="home"
      class="home-hero"
      @mouseenter="stopCarousel"
      @mouseleave="startCarousel"
    >
      <div
        v-for="(slide, index) in slides"
        :key="slide.id"
        class="home-slide"
        :class="{ active: currentSlide === index }"
        :style="{ backgroundImage: `url(${slide.image})` }"
      />
      <div class="home-hero-shade" />

      <div class="home-hero-inner">
        <div :key="slides[currentSlide].id" class="home-hero-copy">
          <p class="home-eyebrow mono">{{ slides[currentSlide].eyebrow }}</p>
          <h1>{{ slides[currentSlide].title }}</h1>
          <p class="home-hero-desc">{{ slides[currentSlide].description }}</p>
          <div class="home-hero-actions">
            <button type="button" class="home-cta-primary" @click="enterWorkspace">
              进入设计工作台
            </button>
            <button type="button" class="home-cta-secondary" @click="scrollTo('spaces')">
              查看设计空间
            </button>
          </div>
        </div>
      </div>

      <button type="button" class="home-arrow prev" aria-label="上一张" @click="prevSlide">
        ‹
      </button>
      <button type="button" class="home-arrow next" aria-label="下一张" @click="nextSlide">
        ›
      </button>

      <div class="home-hero-foot">
        <div class="home-dots">
          <button
            v-for="(slide, index) in slides"
            :key="slide.id"
            type="button"
            class="home-dot"
            :class="{ active: currentSlide === index }"
            :aria-label="`切换到第 ${index + 1} 张`"
            @click="goSlide(index)"
          />
        </div>
        <span class="home-counter mono">
          {{ String(currentSlide + 1).padStart(2, '0') }} / {{ String(slides.length).padStart(2, '0') }}
        </span>
      </div>
    </section>

    <!-- 设计空间：内容层为实色卡片，不使用玻璃 -->
    <section id="spaces" class="home-section home-spaces">
      <div class="home-container">
        <header class="home-section-head">
          <p class="home-section-eyebrow mono">STUDIO ROOMS / 01</p>
          <h2>四个空间，<br />一条完整链路。</h2>
          <p class="home-section-desc">
            从鞋面生成到车间工单，每个空间独立清晰，又彼此连接。
          </p>
        </header>

        <div class="home-room-grid">
          <article v-for="room in rooms" :key="room.code" class="home-room-card">
            <div class="home-room-top">
              <span class="home-room-code mono">{{ room.code }}</span>
              <span class="home-room-role mono">{{ room.role }}</span>
            </div>
            <h3>{{ room.title }}</h3>
            <p>{{ room.description }}</p>
            <div class="home-room-foot">
              <span class="mono">{{ room.meta }}</span>
              <button type="button" class="home-room-link" @click="goRoom(room.path)">
                进入 <span>→</span>
              </button>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- 工艺流程：实色深色区块 -->
    <section id="flow" class="home-section home-flow">
      <div class="home-container">
        <header class="home-section-head light">
          <p class="home-section-eyebrow mono">WORKFLOW / 02</p>
          <h2>从灵感到车间，<br />只隔四步。</h2>
        </header>

        <div class="home-flow-grid">
          <div v-for="step in steps" :key="step.no" class="home-step">
            <span class="home-step-no mono">{{ step.no }}</span>
            <h3>{{ step.title }}</h3>
            <p>{{ step.description }}</p>
          </div>
        </div>

        <button type="button" class="home-flow-cta" @click="enterWorkspace">
          开始一次鞋面设计 <span>→</span>
        </button>
      </div>
    </section>

    <!-- 系统能力：实色内容层 -->
    <section id="capabilities" class="home-section home-capabilities">
      <div class="home-container">
        <header class="home-section-head">
          <p class="home-section-eyebrow mono">SYSTEM / 03</p>
          <h2>设计、工艺、制造，<br />在同一张画布上。</h2>
        </header>

        <div class="home-cap-grid">
          <div v-for="item in capabilities" :key="item.label" class="home-cap">
            <span class="home-cap-label mono">{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
            <p>{{ item.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <footer class="home-footer">
      <div class="home-container home-footer-inner">
        <div>
          <p class="mono">鞋绘智搭 / SHOE DESIGN SYSTEM</p>
          <p class="home-footer-note">Design · Engineering · Production</p>
        </div>
        <button type="button" class="home-footer-link" @click="handleAuth">
          登入注册 →
        </button>
      </div>
    </footer>

    <!-- 底部分段胶囊：高 44px，圆角 999px，玻璃层 -->
    <nav class="home-segmented glass" aria-label="页面分段导航">
      <button
        v-for="item in segments"
        :key="item.id"
        type="button"
        class="home-segment"
        :class="{ active: activeSection === item.id }"
        @click="scrollTo(item.id)"
      >
        {{ item.label }}
      </button>
    </nav>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import '../styles/home.css'

const router = useRouter()
const auth = useAuthStore()

const navItems = [
  { id: 'home', label: '首页' },
  { id: 'spaces', label: '设计空间' },
  { id: 'flow', label: '工艺流程' },
  { id: 'capabilities', label: '系统能力' },
]

const segments = [
  { id: 'home', label: '首页' },
  { id: 'spaces', label: '空间' },
  { id: 'flow', label: '流程' },
  { id: 'capabilities', label: '能力' },
]

const slides = [
  {
    id: 'generate',
    image: '/images/hero-01.jpg',
    eyebrow: 'AI UPPER GENERATION',
    title: '从一句话，\n到一个鞋面。',
    description: '文本或参考图生成 2D 鞋面草图，进入可编辑的设计工作台。',
  },
  {
    id: 'analyze',
    image: '/images/hero-02.jpg',
    eyebrow: '2D / CRAFT DATA',
    title: '平面之下，\n结构浮现。',
    description: '工艺解析识别裁片、车线与冲孔，输出可进入 BOM 与工单的几何数据。',
  },
  {
    id: 'produce',
    image: '/images/hero-03.jpg',
    eyebrow: 'BOM / WORK ORDER',
    title: '从设计，\n到车间。',
    description: 'BOM 核算与车间工单衔接，物料、损耗与生产状态清晰可见。',
  },
]

const rooms = [
  {
    code: 'ROOM 01',
    role: 'DESIGNER / ADMIN',
    title: '设计工作台',
    description: '文字或参考图生成鞋面，框选局部重绘，标记工艺细节；内置经典板鞋、训练鞋与短靴的 360° 3D 预览，保存项目版本。',
    meta: '2D · 3D · VERSION',
    path: '/projects',
  },
  {
    code: 'ROOM 02',
    role: 'ALL ROLES',
    title: '素材库',
    description: '上传鞋样素材，自动生成标签，关键词检索，选中后直接作为工作台参考图。',
    meta: 'UPLOAD · TAGS · SEARCH',
    path: '/materials',
  },
  {
    code: 'ROOM 03',
    role: 'PATTERN MAKER / ADMIN',
    title: 'BOM 核算',
    description: '读取裁片坐标，计算净面积与损耗，生成面料与辅料清单，导出 CSV。',
    meta: 'AREA · LOSS · ACCESSORY',
    path: '/bom',
  },
  {
    code: 'ROOM 04',
    role: 'PATTERN MAKER / ADMIN',
    title: '车间工单',
    description: '关联项目与 BOM，下发工单，流转生产状态，导出工单与工艺 PDF。',
    meta: 'STATUS · PDF · EXPORT',
    path: '/work-orders',
  },
]

const steps = [
  {
    no: '01',
    title: '生成鞋面',
    description: '文本或参考图，得到可编辑的 2D 鞋面草图。',
  },
  {
    no: '02',
    title: '工艺解析',
    description: '识别裁片、车线、冲孔，输出坐标与风险提示。',
  },
  {
    no: '03',
    title: '数据与核算',
    description: '裁片数据进入 BOM，设计稿进入版本与工单链路。',
  },
  {
    no: '04',
    title: '工单下发',
    description: '生产要求与物料清单汇入车间工单。',
  },
]

const capabilities = [
  {
    label: 'DESIGN',
    value: '2D → BOM',
    description: '同一份鞋面数据，在二维画布、工艺解析与 BOM 之间流转。',
  },
  {
    label: 'ANALYZE',
    value: 'CRAFT DATA',
    description: '裁片、车线、冲孔与风险提示，转换成可用的几何坐标。',
  },
  {
    label: 'PRODUCE',
    value: 'BOM → PDF',
    description: '物料、损耗、工单状态与生产 PDF，在一条链路中沉淀。',
  },
]

const activeSection = ref('home')
const currentSlide = ref(0)
let carouselTimer = null

function scrollTo(id) {
  if (id === 'home') {
    window.scrollTo({ top: 0, behavior: 'smooth' })
    activeSection.value = 'home'
    return
  }
  const target = document.getElementById(id)
  if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function onScroll() {
  const probe = window.scrollY + window.innerHeight * 0.35
  let current = 'home'
  for (const item of navItems) {
    const target = document.getElementById(item.id)
    if (target && target.offsetTop <= probe) current = item.id
  }
  activeSection.value = current
}

function startCarousel() {
  stopCarousel()
  carouselTimer = setInterval(() => {
    currentSlide.value = (currentSlide.value + 1) % slides.length
  }, 7000)
}

function stopCarousel() {
  if (carouselTimer) {
    clearInterval(carouselTimer)
    carouselTimer = null
  }
}

function goSlide(index) {
  currentSlide.value = index
  startCarousel()
}

function nextSlide() {
  goSlide((currentSlide.value + 1) % slides.length)
}

function prevSlide() {
  goSlide((currentSlide.value - 1 + slides.length) % slides.length)
}

function handleAuth() {
  if (auth.isLoggedIn) {
    router.push(auth.canUseProjects ? '/projects' : '/materials')
    return
  }
  router.push('/login')
}

function enterWorkspace() {
  handleAuth()
}

function goRoom(path) {
  router.push(path)
}

onMounted(() => {
  startCarousel()
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})

onBeforeUnmount(() => {
  stopCarousel()
  window.removeEventListener('scroll', onScroll)
})
</script>

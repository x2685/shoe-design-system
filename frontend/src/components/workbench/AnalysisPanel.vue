<template>
  <aside class="wb-right">
    <div class="panel-head">
      <p class="eyebrow mono">CRAFT / ANALYSIS</p>
      <h2>工艺解析</h2>
      <p class="panel-meta mono">PIECES · STITCHES · HOLES</p>
    </div>

    <div v-if="!analysis" class="analysis-empty grid-surface">
      <p class="state-code mono">NO DATA</p>
      <h3>尚未解析</h3>
      <p>点击顶部「工艺解析」，分析当前画布中的裁片、车线与冲孔。</p>
    </div>

    <template v-else>
      <a
        v-if="analysis.annotated_image_url"
        class="annotated"
        :href="analysis.annotated_image_url"
        target="_blank"
        rel="noreferrer"
      >
        <img :src="analysis.annotated_image_url" alt="工艺解析标注图" />
        <span class="annotated-tip mono">OPEN ANNOTATED ↗</span>
      </a>

      <div class="analysis-stats">
        <div class="stat">
          <span class="mono">裁片</span>
          <strong>{{ analysis.summary.piece_count }}</strong>
        </div>
        <div class="stat">
          <span class="mono">车线</span>
          <strong>{{ analysis.summary.stitch_count }}</strong>
        </div>
        <div class="stat">
          <span class="mono">冲孔</span>
          <strong>{{ analysis.summary.hole_count }}</strong>
        </div>
      </div>

      <section class="analysis-block">
        <h3 class="mono">RISK / 风险提示</h3>
        <ul class="risk-list">
          <li v-for="(risk, index) in risks" :key="index" :class="`level-${risk.level}`">
            <el-icon>
              <CircleCheck v-if="risk.level === 'ok'" />
              <Warning v-else />
            </el-icon>
            <span>{{ risk.text }}</span>
          </li>
        </ul>
      </section>

      <section class="analysis-block">
        <h3 class="mono">PIECES / 裁片</h3>
        <ul class="piece-list">
          <li v-for="piece in analysis.pieces" :key="piece.id">
            <span class="piece-swatch" :style="{ background: piece.color }"></span>
            <span class="piece-name">{{ piece.name }}</span>
            <span class="piece-meta mono">
              {{ formatArea(piece.area) }} · {{ piece.polygon.length }} 点
            </span>
          </li>
          <li v-if="!analysis.pieces.length" class="muted">未识别到裁片</li>
        </ul>
      </section>

      <section class="analysis-block">
        <h3 class="mono">CRAFT TEXT / 工艺说明</h3>
        <pre class="craft-text">{{ analysis.craft_text }}</pre>
      </section>
    </template>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { CircleCheck, Warning } from '@element-plus/icons-vue'

const props = defineProps({
  analysis: { type: Object, default: null },
})

function formatArea(value) {
  return `${Math.round(Number(value) || 0).toLocaleString('zh-CN')} px²`
}

// 基于解析结果生成前端风险提示（后端模型后续可提供更精确的风险项）
const risks = computed(() => {
  const data = props.analysis
  if (!data) return []

  const list = []
  const summary = data.summary || {}

  if ((summary.piece_count || 0) < 2) {
    list.push({ level: 'high', text: '裁片识别不足：线稿可能未闭合，或背景对比度偏低。' })
  }
  if ((summary.stitch_count || 0) === 0) {
    list.push({ level: 'medium', text: '未检测到车线：需要人工补充走线路径。' })
  }
  if ((summary.hole_count || 0) > 24) {
    list.push({ level: 'medium', text: '冲孔数量偏多：注意孔位间距与车线的安全距离。' })
  }
  const tinyPieces = (data.pieces || []).filter((piece) => piece.area < 2000)
  if (tinyPieces.length) {
    list.push({
      level: 'low',
      text: `存在 ${tinyPieces.length} 个过小裁片，可能是误识别或碎线，请人工复核。`,
    })
  }
  if (!list.length) {
    list.push({ level: 'ok', text: '未发现明显工艺风险，可继续保存版本。' })
  }
  return list
})
</script>

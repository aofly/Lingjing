<script setup lang="ts">
import { ChevronRight, ArrowUpRight } from 'lucide-vue-next'
import picks from '../../data/flagships.json'
import { brandColor, type Datum } from '~/utils/panorama'

const props = defineProps<{
  current: boolean
  metric: Indicator
  records: Datum[]
}>()
defineEmits<{ explore: [brand: string] }>()

// Records are chronological strict improvements. Equal scores keep the first observation.
const rows = computed(() => {
  const best = new Map(props.records.map((p) => [p.brand, p]))
  const entries = props.current
    ? Object.entries(picks.brands)
    : [...best.values()].sort((a, b) => b.vy - a.vy).map((p) => [p.brand, p.id] as const)
  return entries.map(([brand, id]) => {
    const model = byId.get(id)!
    const entry = epochById.get(id)
    return { brand, model, entry, peak: best.get(brand), score: reading(entry, props.metric) }
  })
})
const eciMax = Math.ceil(Math.max(...epochData.map((p) => p.eci)) / 10) * 10
const ceiling = computed(() => (props.metric === 'eci' ? eciMax : 100))
</script>

<template>
  <div class="board">
    <p v-if="current">
      灵境编辑选取 · {{ picks.asOf }} ·
      {{ rows.length }} 个品牌的通用代表款，含预览版。切换评测不更换型号。
    </p>
    <p v-else>{{ rows.length }} 个品牌 · 截至所选日各品牌首次取得最高分的版本，按成绩排列。</p>
    <div class="board-head">
      <span>品牌 / 全系</span
      ><span>{{ current ? '当前旗舰 · 官方事件' : '纪录模型 · Epoch 日期' }}</span>
      <span>{{ indicators[metric][0] }} · 0 – {{ ceiling }}{{ metric === 'eci' ? '' : '%' }}</span>
      <span>{{
        current ? '品牌历史最高 · 同指标' : metric === 'eci' ? 'ECI 估计区间' : '测试开始日期'
      }}</span>
    </div>
    <div class="board-list" :class="{ curated: current }" :key="String(current) + metric">
      <div
        v-for="r in rows"
        :key="r.brand"
        class="board-row"
        :style="{ '--accent': brandColor(r.brand) }"
      >
        <button @click="$emit('explore', r.brand)" :aria-label="'查看 ' + r.brand + ' 全系'">
          <Logo :model="r.model" /><span>{{ r.brand }}</span
          ><ChevronRight />
        </button>
        <NuxtLink :to="detail(r.model)" class="board-model">
          {{ current ? r.model.name : r.entry?.name }}
          <small>{{ current ? r.model.released + ' · ' + r.model.event : r.entry?.date }}</small>
        </NuxtLink>
        <div class="board-score">
          <div v-if="r.score !== undefined" class="board-track">
            <i :style="{ width: (100 * r.score) / ceiling + '%' }" />
          </div>
          <b>{{ r.score === undefined ? '暂无成绩' : metricText(r.entry, metric) }}</b>
        </div>
        <NuxtLink v-if="current && r.peak" :to="detail(byId.get(r.peak.id)!)" class="board-best">
          {{ metricText(r.peak.entry, metric) }} ·
          {{ r.peak.id === r.model.id ? '同款' : r.peak.name }} <ArrowUpRight />
        </NuxtLink>
        <small v-else-if="current">暂无历史成绩</small>
        <small v-else
          ><span class="mobile-label">{{ metric === 'eci' ? '估计区间 ' : '测试开始 ' }}</span
          >{{
            metric === 'eci'
              ? r.entry?.ci?.join(' – ') || '区间未提供'
              : r.entry?.runs[metric]?.started?.slice(0, 10) || '测试日期未提供'
          }}</small
        >
      </div>
      <p v-if="!rows.length" class="text-center">截至此日没有可比记录</p>
    </div>
  </div>
</template>

<style scoped>
.mobile-label {
  display: none;
}
.board {
  font-size: 13px;
  color: var(--text);
}
.board p {
  padding: 16px 2px;
  color: var(--muted);
}
.board-row,
.board-head {
  display: grid;
  grid-template-columns: 1fr 1.45fr 1.6fr 1.25fr;
  align-items: center;
  gap: 20px;
  padding: 12px 14px;
}
.board-head {
  background: var(--soft);
  border-radius: 9px;
  font-size: 12px;
}
.board-list {
  max-height: calc(var(--stage) + 82px);
  overflow: auto;
  scrollbar-width: thin;
  margin: 4px 0 12px;
}
.board-list.curated {
  max-height: none;
}
.board-row {
  border-bottom: 1px solid var(--line);
  min-height: 64px;
}
.board-row:hover {
  background: var(--soft);
}
.board-row button,
.board-score {
  display: flex;
  gap: 10px;
  align-items: center;
  font-weight: 600;
}
.board-row button {
  text-align: left;
  color: var(--ink);
}
.board-row :deep(.logo) {
  width: 26px;
  height: 26px;
}
.board-row svg {
  width: 14px;
  height: 14px;
  display: inline;
  color: var(--muted);
}
.board-model {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
}
.board-row :is(button, a):hover {
  color: var(--blue);
}
.board-row small {
  display: block;
  color: var(--muted);
  font-size: 12px;
  font-weight: 400;
}
.board-track {
  flex: 1;
  height: 7px;
  border-radius: 5px;
  background: var(--soft);
  overflow: hidden;
}
.board-track i {
  display: block;
  height: 100%;
  background: var(--accent);
  border-radius: 5px;
}
.board-score b {
  margin-left: auto;
  min-width: 58px;
  text-align: right;
  color: var(--ink);
  font-size: 14px;
}
@media (max-width: 800px) {
  .board-head {
    display: none;
  }
  .mobile-label {
    display: block;
    font-size: 11px;
  }
  .board-row {
    grid-template-columns: 1fr auto;
    gap: 6px;
    padding: 12px 3px;
  }
  .board-row button {
    font-size: 12px;
    gap: 5px;
  }
  .board-row :deep(.logo) {
    width: 19px;
    height: 19px;
  }
  .board-model {
    grid-column: 1;
    grid-row: 2;
  }
  .board-score {
    grid-column: 2;
    grid-row: 1;
    width: 110px;
  }
  .board-best,
  .board-row > small {
    grid-column: 2;
    grid-row: 2;
    text-align: right;
    max-width: 124px;
    font-size: 12px;
  }
  .board-best:before {
    content: '峰值 ';
    color: var(--muted);
  }
  .board p {
    font-size: 12px;
  }
}
</style>

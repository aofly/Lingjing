<script setup lang="ts">
import { Plus, Check, ChartScatter } from 'lucide-vue-next'
const route = useRoute()
const onlyOpen = ref(false)
const plot = ref(false)
const metric = computed<Metric>(() =>
  Object.hasOwn(metrics, String(route.query.metric)) ? (route.query.metric as Metric) : 'score',
)
const ranked = computed(() =>
  models
    .filter((m) => m[metric.value] !== null && (!onlyOpen.value || m.open))
    .sort((a, b) => b[metric.value]! - a[metric.value]!),
)
const max = computed(() => Math.max(1, ranked.value[0]?.[metric.value] ?? 0))
const { compare, selection } = useLibrary()
useSeoMeta({
  title: 'AI 模型排行',
  description: '按 Artificial Analysis 智能、编程智能体、多语言等单项评测指数查看模型排名。',
})
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <h1>模型排行</h1>
      <p>依据 Artificial Analysis 单项指数排序，同分并列。仅展示已收录对应分数的模型。</p>
    </div>
    <div class="flex flex-wrap items-center gap-3 mb-6">
      <NuxtLink
        v-for="(name, k) in metrics"
        :key="k"
        :to="'/rankings?metric=' + k"
        class="btn"
        :class="{ active: metric === k }"
        >{{ name }}</NuxtLink
      >
      <button class="btn" :class="{ active: plot }" @click="plot = !plot" :aria-expanded="plot">
        <ChartScatter />费用分析
      </button>
      <label class="ml-auto flex items-center gap-2"
        ><input v-model="onlyOpen" type="checkbox" />仅开放权重</label
      >
    </div>
    <LazyPriceChart v-if="plot && ranked.length" :items="ranked" :metric="metric" />
    <div class="panel rank">
      <div class="ranking muted">
        <span>排名</span><span>模型 · {{ ranked.length }}</span
        ><span>{{ metrics[metric] }}</span
        ><span>输入 / 1M</span><span>上下文</span><span>对比</span>
      </div>
      <div class="ranking" v-for="m in ranked" :key="m.id">
        <b>{{ ranked.findIndex((x) => x[metric] === m[metric]) + 1 }}</b>
        <NuxtLink :to="detail(m)" class="flex gap-3 items-center"
          ><Logo :model="m" /><strong>{{ m.name }}</strong></NuxtLink
        >
        <div class="meter">
          <i><em :style="{ width: (m[metric]! / max) * 100 + '%' }"></em></i><b>{{ m[metric] }}</b>
        </div>
        <span>{{ money(m.input) }}</span><span>{{ contextSize(m.context) }}</span>
        <button
          class="add"
          :aria-label="'对比 ' + m.name"
          :class="{ active: selection.includes(m.id) }"
          @click="compare(m.id)"
        >
          <Check v-if="selection.includes(m.id)" /><Plus v-else />
        </button>
      </div>
      <div v-if="!ranked.length" class="empty">此条件下暂无评测数据。</div>
    </div>
    <p class="footnote">
      来源为 OpenRouter 的 Artificial Analysis 评测字段 ·
      {{ updated }}。条形相对于当前最高分绘制，指数非百分比。<NuxtLink to="/about" class="blue"
        >数据说明</NuxtLink
      >
    </p>
  </div>
</template>

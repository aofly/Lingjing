<script setup lang="ts">
import { NuxtLink } from '#components'
import { Plus, Check, ChartScatter } from 'lucide-vue-next'
const route = useRoute()
const router = useRouter()
const onlyOpen = computed({
  get: () => route.query.only === 'open',
  set: (enabled: boolean) => {
    router.replace({ query: { ...route.query, only: enabled ? 'open' : undefined } })
  },
})
const rankingLink = (key: string) => ({
  path: '/rankings',
  query: { metric: key, only: onlyOpen.value ? 'open' : undefined },
})
const plot = ref(false)
const metric = computed<Metric>(() =>
  Object.hasOwn(metrics, String(route.query.metric)) ? (route.query.metric as Metric) : 'score',
)
const aaRanked = computed(() =>
  models
    .filter((m) => m[metric.value] !== null && (!onlyOpen.value || m.open))
    .sort((a, b) => b[metric.value]! - a[metric.value]!),
)
const aa = computed(() => Object.hasOwn(metrics, String(route.query.metric)))
const indicator = computed<Indicator>(() =>
  indicatorKeys.includes(route.query.metric as Indicator)
    ? (route.query.metric as Indicator)
    : 'eci',
)
const value = (m: Model) =>
  aa.value ? m[metric.value] : reading(epochById.get(m.id), indicator.value)
const ranked = computed(() =>
  aa.value
    ? aaRanked.value
    : models
        .filter((m) => value(m) != null && (!onlyOpen.value || epochById.get(m.id)?.open))
        .sort((a, b) => value(b)! - value(a)!),
)
const ranks = computed(() => {
  let rank = 0
  return ranked.value.map((m, i, list) => {
    if (!i || value(m) !== value(list[i - 1]!)) rank = i + 1
    return rank
  })
})
const max = computed(() => Math.max(1, ranked.value.length ? value(ranked.value[0]!)! : 0))
const { compare, selection } = useLibrary()
useSeoMeta({
  title: 'AI 模型能力评测',
  description:
    '按 Epoch AI 综合能力指数、科学推理、数学、软件工程等单项或 Artificial Analysis 评测查看模型表现。',
})
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <h1>模型能力评测</h1>
      <p>
        {{ aa ? 'Artificial Analysis 指数' : indicators[indicator][1] }} ·
        同一指标内按原始值排序，同分并列。{{ aa ? '' : '点击分数在全景图定位。' }}
      </p>
    </div>
    <div class="flex gap-3 mb-4">
      <NuxtLink class="btn" :class="{ active: !aa }" :to="rankingLink('eci')">Epoch AI</NuxtLink>
      <NuxtLink class="btn" :class="{ active: aa }" :to="rankingLink('score')"
        >Artificial Analysis</NuxtLink
      >
    </div>
    <div class="flex flex-wrap items-center gap-3 mb-6">
      <template v-if="!aa">
        <NuxtLink
          v-for="k in indicatorKeys"
          :key="k"
          :to="rankingLink(k)"
          class="btn"
          :class="{ active: indicator === k }"
          >{{ indicators[k][0] }}</NuxtLink
        >
        <NuxtLink
          :to="{
            path: '/',
            query: { scope: 'all', y: indicator, only: onlyOpen ? 'open' : undefined },
            hash: '#panorama',
          }"
          class="blue"
          >查看全景 ↗</NuxtLink
        > </template
      ><template v-else>
        <NuxtLink
          v-for="(name, k) in metrics"
          :key="k"
          :to="rankingLink(k)"
          class="btn"
          :class="{ active: metric === k }"
          >{{ name }}</NuxtLink
        >
        <button class="btn" :class="{ active: plot }" @click="plot = !plot" :aria-expanded="plot">
          <ChartScatter />费用分析
        </button> </template
      ><label class="ml-auto flex items-center gap-2"
        ><input v-model="onlyOpen" type="checkbox" />仅开放权重</label
      >
    </div>
    <LazyPriceChart v-if="aa && plot && aaRanked.length" :items="aaRanked" :metric="metric" />
    <div class="panel rank">
      <div class="ranking muted">
        <span>排名</span><span>模型 · {{ ranked.length }}</span
        ><span>{{ aa ? metrics[metric] : indicators[indicator][0] }}</span
        ><span>{{ aa ? '开发者' : '品牌' }}</span
        ><span>{{ aa ? '官方时间' : 'Epoch 日期' }}</span
        ><span>对比</span>
      </div>
      <div class="ranking" v-for="(m, i) in ranked" :key="m.id">
        <b>{{ ranks[i] }}</b>
        <NuxtLink :to="detail(m)" class="flex gap-3 items-center"
          ><Logo :model="m" /><strong>{{ m.name }}</strong></NuxtLink
        >
        <component
          :is="aa ? 'div' : NuxtLink"
          class="meter"
          v-bind="
            aa ? {} : { to: inPanorama(m.id, indicator, onlyOpen), title: '在全景图定位 ' + m.name }
          "
        >
          <i><em :style="{ width: (value(m)! / max) * 100 + '%' }"></em></i
          ><b>{{ aa ? m[metric] : metricText(epochById.get(m.id), indicator) }}</b>
        </component>
        <span>{{ aa ? m.provider : epochById.get(m.id)?.brand }}</span
        ><span>{{ aa ? m.released || '—' : epochById.get(m.id)?.date }}</span>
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
    <p v-if="!aa" class="footnote">
      Epoch AI · {{ epochDay }}。{{
        indicator === 'eci'
          ? 'ECI 为综合能力指数，微小差异需结合估计区间理解。'
          : '原始均分按百分比显示，模型配置详见详情页。'
      }}条形相对于当前最高分绘制。<NuxtLink class="blue" to="/about#epoch">数据说明</NuxtLink>
    </p>
    <p v-else class="footnote">
      来源为 OpenRouter 的 Artificial Analysis 评测字段 ·
      {{ updated }}。条形相对于当前最高分绘制，指数非百分比。<NuxtLink to="/about" class="blue"
        >数据说明</NuxtLink
      >
    </p>
  </div>
</template>

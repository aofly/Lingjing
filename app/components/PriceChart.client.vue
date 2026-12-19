<script setup lang="ts">
import { init, use, type ECharts } from 'echarts/core'
import { ScatterChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
use([ScatterChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{ items: Model[]; metric: Metric }>()
const ratio = ref(0.25)
const { dark } = useLibrary()
const root = ref<HTMLDivElement>()
const focus = ref<Model>()
let chart: ECharts | undefined
const cost = (m: Model) => m.input! + m.output! * ratio.value
const priced = computed(() =>
  props.items.filter((m) => m.input !== null && m.output !== null && cost(m) > 0),
)
function draw() {
  if (!chart) return
  const label = dark.value ? '#aab9d6' : '#66758c'
  const axis = {
    axisLine: { show: false },
    axisLabel: { color: label },
    splitLine: { lineStyle: { color: label, opacity: 0.15, type: 'dashed' } },
  }
  const points = priced.value
  focus.value = points[0]
  chart.setOption({
    grid: { left: 42, right: 30, bottom: 36, top: 18 },
    tooltip: {
      trigger: 'item',
      renderMode: 'richText',
      formatter: ({ dataIndex: i }: { dataIndex: number }) => {
        const m = points[i]!
        return (
          m.name +
          '\n' +
          metrics[props.metric] +
          '  ' +
          m[props.metric] +
          '\n预计费用  ' +
          money(cost(m))
        )
      },
    },
    xAxis: { ...axis, type: 'log', axisLabel: { color: label, formatter: '${value}' } },
    yAxis: { ...axis, type: 'value', minInterval: 1, scale: true },
    series: [
      {
        type: 'scatter',
        symbolSize: 14,
        data: points.map((m) => ({
          name: m.name,
          value: [cost(m), m[props.metric]],
          itemStyle: { color: m.open ? '#0dbc94' : '#3269ff', opacity: 0.78 },
        })),
      },
    ],
  })
}
// Nuxt can mount the client wrapper before its DOM ref is available.
watch(
  root,
  (element, _, cleanup) => {
    if (!element) return
    chart = init(element, undefined, { renderer: 'svg' })
    chart.on('click', (p) => {
      focus.value = priced.value[p.dataIndex]
    })
    const observer = new ResizeObserver(() => chart?.resize())
    observer.observe(element)
    cleanup(() => {
      observer.disconnect()
      chart?.dispose()
      chart = undefined
    })
    draw()
  },
  { flush: 'post' },
)
watch([priced, () => props.metric, dark], draw)
</script>
<template>
  <section class="panel pad mb-6">
    <div class="flex flex-wrap gap-4 items-center picker">
      <h2 class="mr-auto">费用与{{ metrics[metric] }}</h2>
      <span class="blue">● 非开放权重</span><span class="green">● 开放权重</span>
      <select v-model="ratio" aria-label="用量">
        <option :value="0.1">输入 100 万 · 输出 10 万</option>
        <option :value="0.25">输入 100 万 · 输出 25 万</option>
        <option :value="1">输入 100 万 · 输出 100 万</option>
      </select>
    </div>
    <p class="muted mt-4">
      横轴为累计文本费用（美元，对数刻度），纵轴为指数。越靠左上，费用越低、得分越高。点击圆点查看模型。
    </p>
    <div ref="root" class="chart" role="img" aria-label="模型基准费用与评测分数散点图"></div>
    <NuxtLink v-if="focus" class="flex flex-wrap items-center gap-3 mt-4" :to="detail(focus)">
      <Logo :model="focus" style="width: 26px; height: 26px" /><strong>{{ focus.name }}</strong>
      <span class="muted">{{ metrics[metric] }} {{ focus[metric] }}</span
      ><b class="blue">{{ money(cost(focus)) }} →</b>
    </NuxtLink>
  </section>
</template>

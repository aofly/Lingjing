<script setup lang="ts">
import { init, use, type ECharts } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
use([BarChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{ months: string[]; counts: number[]; month: string }>()
const emit = defineEmits<{ select: [string] }>()
const root = ref<HTMLDivElement>()
let chart: ECharts
let observer: ResizeObserver
const { dark } = useLibrary()
function draw() {
  const label = dark.value ? '#aab9d6' : '#768399'
  chart.setOption({
    grid: { left: 34, right: 10, bottom: 28, top: 18 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, renderMode: 'richText' },
    xAxis: {
      type: 'category',
      data: props.months,
      axisTick: { show: false },
      axisLabel: { color: label, hideOverlap: true },
      axisLine: { show: false },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { color: label },
      splitLine: { lineStyle: { color: label, opacity: 0.15, type: 'dashed' } },
    },
    series: [
      {
        name: '上架模型数',
        type: 'bar',
        barMaxWidth: 38,
        itemStyle: { borderRadius: [4, 4, 0, 0] },
        data: props.counts.map((value, i) => ({
          value,
          itemStyle: { color: props.months[i] === props.month ? '#235fff' : '#8cb1ff' },
        })),
      },
    ],
  })
}
onMounted(() => {
  chart = init(root.value!, undefined, { renderer: 'svg' })
  chart.on('click', (p) => emit('select', p.name))
  draw()
  observer = new ResizeObserver(() => chart.resize())
  observer.observe(root.value!)
})
watch([() => props.counts, () => props.month, dark], draw)
onBeforeUnmount(() => {
  observer.disconnect()
  chart.dispose()
})
</script>
<template>
  <div
    ref="root"
    class="chart"
    role="img"
    aria-label="按月统计当前收录模型的上架数量，点击柱形筛选月份"
  ></div>
</template>

<script setup lang="ts">
import { init, use, type ECharts } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
use([BarChart, GridComponent, TooltipComponent, SVGRenderer])
const props = defineProps<{ years: string[]; counts: number[]; year: string }>()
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
      data: props.years,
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
        name: '收录节点',
        type: 'bar',
        barMaxWidth: 62,
        itemStyle: { borderRadius: [4, 4, 0, 0] },
        data: props.counts.map((value, i) => ({
          value,
          itemStyle: { color: props.years[i] === props.year ? '#235fff' : '#8cb1ff' },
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
watch([() => props.counts, () => props.year, dark], draw)
onBeforeUnmount(() => {
  observer.disconnect()
  chart.dispose()
})
</script>
<template>
  <div ref="root" class="chart" role="img" aria-label="按年统计收录节点，点击柱形筛选年份"></div>
</template>

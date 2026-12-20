<script setup lang="ts">
import { init, use, type ECharts, type EChartsCoreOption } from 'echarts/core'
import { BarChart, LineChart, ScatterChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, DataZoomComponent } from 'echarts/components'
import { LabelLayout } from 'echarts/features'
import { CanvasRenderer } from 'echarts/renderers'
use([
  LabelLayout,
  BarChart,
  LineChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  CanvasRenderer,
])
const props = defineProps<{ options: EChartsCoreOption }>()
const emit = defineEmits<{ select: [id: string] }>()
const node = ref<HTMLElement>()
const { dark } = useLibrary()
let chart: ECharts | undefined, size: ResizeObserver
function render() {
  if (!chart || !node.value) return
  const css = getComputedStyle(node.value)
  const base = {
    axisLabel: { color: css.getPropertyValue('--text'), hideOverlap: true, fontSize: 11 },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: css.getPropertyValue('--line'), type: 'dashed' } },
    axisLine: { show: false },
  }
  const opts = props.options
  chart.setOption(
    {
      animationDuration: 280,
      useUTC: true,
      grid: { top: 24, left: 12, right: 24, bottom: 56, containLabel: true },
      tooltip: {
        trigger: 'item',
        confine: true,
        renderMode: 'richText',
        backgroundColor: css.getPropertyValue('--paper'),
        textStyle: { color: css.getPropertyValue('--ink') },
        borderColor: css.getPropertyValue('--line'),
        formatter: (p: { data: { tip: string } }) => p.data.tip,
      },
      dataZoom: [
        {
          type: 'slider',
          bottom: 7,
          height: 21,
          brushSelect: false,
          showDetail: false,
          borderColor: css.getPropertyValue('--line'),
          fillerColor: '#4788ff22',
          textStyle: { color: css.getPropertyValue('--text') },
        },
        { type: 'inside', zoomOnMouseWheel: 'ctrl', moveOnMouseMove: 'shift' },
      ],
      ...opts,
      xAxis: {
        ...base,
        ...(opts.xAxis as object),
        axisLabel: { ...base.axisLabel, ...(opts.xAxis as any)?.axisLabel },
      },
      yAxis: {
        ...base,
        ...(opts.yAxis as object),
        axisLabel: { ...base.axisLabel, ...(opts.yAxis as any)?.axisLabel },
      },
    },
    { notMerge: true },
  )
}
onMounted(() => {
  chart = init(node.value!)
  chart.on('click', (p) => {
    const id = (p.data as { id?: string })?.id
    if (id) emit('select', id)
  })
  size = new ResizeObserver(() => chart?.resize())
  size.observe(node.value!)
  render()
})
watch([() => props.options, dark], render, { flush: 'post' })
onBeforeUnmount(() => {
  chart?.dispose()
  size?.disconnect()
})
</script>
<template><div class="h-full w-full" ref="node" /></template>

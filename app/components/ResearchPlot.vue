<script setup lang="ts">
import type { EChartsCoreOption } from 'echarts/core'
defineProps<{ options: EChartsCoreOption }>()
const emit = defineEmits<{ select: [id: string] }>()
const ready = ref(false),
  node = ref<HTMLElement>()
let observer: IntersectionObserver
onMounted(() => {
  observer = new IntersectionObserver(
    (entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        ready.value = true
        observer.disconnect()
      }
    },
    { rootMargin: '320px' },
  )
  observer.observe(node.value!)
})
onBeforeUnmount(() => observer?.disconnect())
</script>
<template>
  <div ref="node" class="graph">
    <LazyGraph v-if="ready" :options="options" @select="(id) => emit('select', id)" />
  </div>
</template>

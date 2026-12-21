<script setup lang="ts">
const props = defineProps<{ source: Source; snapshot?: Snapshot; boardDate?: string }>()
const { health, state, stale } = useStatus()
const info = computed(() => health.value[props.source])
const span = computed(() => (props.snapshot || info.value).span)
</script>
<template>
  <div class="credit">
    <a :href="credits[source][1]" target="_blank" rel="noopener">{{ credits[source][0] }} ↗</a>
    <template v-if="info.count">
      <span v-if="span.length"
        >{{ source === 'usage' ? '统计截至' : source === 'arena' ? '榜单发布' : '模型日期至' }}
        {{ boardDate || span[1] }}{{ source === 'usage' ? ' UTC' : '' }}</span
      >
      <span v-if="source !== 'usage'"
        >上游更新 {{ displayTime(snapshot ? snapshot.upstream : info.upstream) }}</span
      >
      <span v-if="source === 'aa'">{{ snapshot ? snapshot.version : info.version }}</span>
      <span v-if="source === 'eci'"
        >ECI 采集 {{ displayTime(snapshot?.synced || info.captured) }}</span
      >
    </template>
    <NuxtLink
      to="/about"
      v-if="
        stale(info) ||
        ['failed', 'blocked'].includes(info.status) ||
        (source === 'usage' && info.version === 'Top 10')
      "
      class="warn"
      >{{
        source === 'usage' && info.version === 'Top 10' ? '公开榜快照' : state(info)
      }}
      ↗</NuxtLink
    >
  </div>
</template>

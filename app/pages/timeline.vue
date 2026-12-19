<script setup lang="ts">
import { ChevronRight } from 'lucide-vue-next'
useSeoMeta({
  title: '模型进化时间线',
  description: '按 OpenRouter 上架时间浏览现有模型，查看每月上架量及不同开发者的模型迭代。',
})
const provider = ref('')
const month = ref('')
const entries = computed(() => models.filter((m) => !provider.value || m.provider === provider.value))
const months: string[] = []
const cursor = new Date(models.at(-1)!.date.slice(0, 7) + '-01T00:00Z')
while (cursor.toISOString().slice(0, 7) <= updated.slice(0, 7)) {
  months.push(cursor.toISOString().slice(0, 7))
  cursor.setUTCMonth(cursor.getUTCMonth() + 1)
}
const groups = computed(() => {
  const values = new Map<string, Model[]>()
  for (const m of entries.value) {
    const key = m.date.slice(0, 7)
    if (!values.has(key)) values.set(key, [])
    values.get(key)!.push(m)
  }
  return values
})
const counts = computed(() => months.map((k) => groups.value.get(k)?.length ?? 0))
const shown = computed(() => [...groups.value].filter(([k]) => !month.value || month.value === k))
watch(provider, () => {
  month.value = ''
})
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <h1>进化时间线</h1>
      <p>按 OpenRouter 上架日期回看当前目录。上架时间可能晚于官方发布，已下架的模型不计入统计。</p>
    </div>
    <div class="panel pad">
      <div class="flex items-center gap-4 flex-wrap picker">
        <h2 class="mr-auto">
          每月上架量 <small class="muted font-normal">· 共 {{ entries.length }} 个</small>
        </h2>
        <select aria-label="开发者" v-model="provider">
          <option value="">全部开发者</option>
          <option v-for="p in providers" :key="p">{{ p }}</option>
        </select>
        <select aria-label="月份" v-model="month">
          <option value="">全部月份</option>
          <option v-for="key in groups.keys()" :key="key">{{ key }}</option>
        </select>
      </div>
      <HistoryChart
        :months="months"
        :counts="counts"
        :month="month"
        @select="month = month === $event ? '' : $event"
      />
    </div>
    <div class="history" v-for="[key, list] in shown" :key="key">
      <h2>
        {{ key }} <small class="muted font-normal">· {{ list.length }} 个</small>
      </h2>
      <div class="panel">
        <NuxtLink v-for="m in list" :key="m.id" class="event" :to="detail(m)">
          <time class="muted">{{ m.date.slice(5) }}</time><Logo :model="m" /><b>{{ m.name }}</b
          ><span class="muted">{{ m.provider }}</span
          ><ChevronRight :size="17" />
        </NuxtLink>
      </div>
    </div>
  </div>
</template>

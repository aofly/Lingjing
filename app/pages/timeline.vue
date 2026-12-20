<script setup lang="ts">
import { Play, Pause } from 'lucide-vue-next'
useHead({ title: '进化史' })
const first = Number(manifest.models.span[0]!.slice(0, 4)),
  last = Number(manifest.models.span[1]!.slice(0, 4))
const year = ref(last),
  playing = ref(false)
const count = computed(
  () => models.filter((m) => m.date && +m.date.slice(0, 4) <= year.value).length,
)
let timer: ReturnType<typeof setInterval>
function toggle() {
  if (playing.value) {
    clearInterval(timer)
    playing.value = false
    return
  }
  if (year.value === last) year.value = first
  playing.value = true
  timer = setInterval(() => {
    year.value = Math.min(year.value + 1, last)
    if (year.value === last) toggle()
  }, 550)
}
onBeforeUnmount(() => clearInterval(timer))
</script>
<template>
  <div class="wrap">
    <div class="timeworld atlas">
      <div class="intro">
        <div class="eyebrow"><i />History</div>
        <h1>进化史</h1>
        <p>截至 {{ year }} 年，已收录 {{ num(count) }} 款有日期的模型。</p>
        <div class="flex items-center gap-4 my-6">
          <button class="btn" @click="toggle" :aria-label="playing ? '暂停回放' : '播放历史'">
            <Pause v-if="playing" /><Play v-else /></button
          ><input
            class="w-full"
            type="range"
            v-model.number="year"
            :min="first"
            :max="last"
            aria-label="地球年份"
          /><b>{{ year }}</b>
        </div>
        <NuxtLink class="blue" :to="{ path: '/models', query: { to: year + '-12-31' } }"
          >查看当时已发布的模型 ↗</NuxtLink
        >
        <Credit source="models" />
      </div>
      <Globe :year="year" />
    </div>
    <Panorama /><Technology />
  </div>
</template>

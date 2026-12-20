<script setup lang="ts">
import { Play, Pause } from 'lucide-vue-next'
import { isoDay, dayOf, type Datum } from '~/utils/panorama'
const props = defineProps<{ bounds: number[]; data: Datum[] }>()
const from = defineModel<number>('from', { required: true })
const to = defineModel<number>('to', { required: true })
const cut = defineModel<number>('cut', { required: true })
const emit = defineEmits<{ play: [] }>()
const lo = computed(() => props.bounds[0]!),
  hi = computed(() => props.bounds[1]!)
const percent = (d: number) => (100 * (d - lo.value)) / (hi.value - lo.value) + '%'
const bins = computed(() => {
  const buckets = new Array(100).fill(0) as number[]
  for (const p of props.data) {
    const i = Math.min(99, Math.floor((100 * (p.day - lo.value)) / (hi.value - lo.value)))
    buckets[i] = buckets[i]! + 1
  }
  const max = Math.max(1, ...buckets)
  return buckets.map((n) => 2 + (26 * n) / max)
})
let timer: ReturnType<typeof setInterval> | undefined
const playing = ref(false)
function pause() {
  clearInterval(timer)
  playing.value = false
}
function restart() {
  pause()
  cut.value = to.value
}
function toggle() {
  if (playing.value) return pause()
  emit('play')
  if (cut.value >= to.value) cut.value = from.value
  playing.value = true
  const step = Math.max(1, Math.ceil((to.value - from.value) / 140))
  timer = setInterval(() => {
    cut.value = Math.min(to.value, cut.value + step)
    if (cut.value >= to.value) pause()
  }, 105)
}
function setFrom(n: number) {
  if (Number.isFinite(n)) from.value = Math.max(lo.value, Math.min(n, to.value - 1))
}
function setTo(n: number) {
  if (Number.isFinite(n)) to.value = Math.min(hi.value, Math.max(n, from.value + 1))
}
function preset(n: number) {
  to.value = hi.value
  from.value = n ? Math.max(lo.value, hi.value - n) : lo.value
  pause()
  cut.value = hi.value
}
function jump(event: MouseEvent) {
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect()
  const n =
    lo.value + Math.round(((hi.value - lo.value) * (event.clientX - rect.left)) / rect.width)
  if (n < (from.value + to.value) / 2) setFrom(n)
  else setTo(n)
}
onBeforeUnmount(pause)
defineExpose({ pause })
</script>
<template>
  <div class="history-brush">
    <button
      class="replay"
      @click="toggle"
      :aria-label="playing ? '暂停回放' : '播放演进'"
      :title="playing ? '暂停回放' : '播放演进'"
    >
      <Pause v-if="playing" fill="currentColor" /><Play v-else fill="currentColor" />
    </button>
    <div class="date-pair" v-if="cut === to">
      <input
        type="date"
        aria-label="起始日期"
        :min="isoDay(lo)"
        :max="isoDay(to - 1)"
        :value="isoDay(from)"
        @change="setFrom(dayOf(($event.target as HTMLInputElement).value))"
      />
      <span>–</span>
      <input
        type="date"
        aria-label="结束日期"
        :min="isoDay(from + 1)"
        :max="isoDay(hi)"
        :value="isoDay(to)"
        @change="setTo(dayOf(($event.target as HTMLInputElement).value))"
      />
    </div>
    <div class="date-pair" v-else>
      回看到 <b class="blue">{{ isoDay(cut) }}</b><button @click="restart">结束回放</button>
    </div>
    <div class="brush-track" @click.self="jump" title="按模型日期统计数量，拖动两端调整时段">
      <i v-for="(h, i) in bins" :key="i" :style="{ height: h + 'px' }" />
      <div :style="{ left: percent(from), right: 'calc(100% - ' + percent(cut) + ')' }" />
      <input
        type="range"
        aria-label="调整起点"
        :aria-valuetext="isoDay(from)"
        :min="lo"
        :max="hi"
        :value="from"
        @input="setFrom(Number(($event.target as HTMLInputElement).value))"
        @click.stop
      />
      <input
        type="range"
        aria-label="调整终点"
        :aria-valuetext="isoDay(to)"
        :min="lo"
        :max="hi"
        :value="to"
        @input="setTo(Number(($event.target as HTMLInputElement).value))"
        @click.stop
      />
    </div>
    <div class="shortcuts">
      <button
        v-for="n in [365, 730, 0]"
        :key="n"
        @click="preset(n)"
        :aria-pressed="from === (n ? Math.max(lo, hi - n) : lo) && to === hi"
      >
        {{ n ? '近' + n / 365 + '年' : '全部' }}
      </button>
    </div>
  </div>
</template>

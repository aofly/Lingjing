<script setup lang="ts">
import periods from '../../generated/periods.json'
const props = defineProps<{ styleControl: boolean }>()
const eras = computed(() =>
  periods.filter((p) => p.key.includes('style') === props.styleControl).reverse(),
)
const era = ref(eras.value[0]!.key)
watch(eras, () => (era.value = eras.value[0]!.key))
type Row = [string, string, number, number, number | null, number | null, number | null, string]
type Day = [string, Row[], number?]
const enabled = ref(false)
const host = ref<HTMLElement>()
let observer: IntersectionObserver
onMounted(() => {
  observer = new IntersectionObserver(
    ([e]) => {
      if (e?.isIntersecting) {
        enabled.value = true
        observer.disconnect()
      }
    },
    { rootMargin: '240px' },
  )
  observer.observe(host.value!)
})
onBeforeUnmount(() => observer?.disconnect())
const series = shallowRef<Day[]>([])
const tracked = ref<string[]>([])
const error = ref(false)
const cursor = ref(0)
const complete = ref(false)
const busy = ref(false)
const detailError = ref(false)
async function loadRecords() {
  if (busy.value || complete.value) return
  const key = era.value
  detailError.value = false
  busy.value = true
  try {
    const full = await $fetch<Day[]>('/arena-history/' + key + '.json')
    if (era.value === key) {
      series.value = full
      complete.value = true
    }
  } catch {
    if (era.value === key) detailError.value = true
  } finally {
    if (era.value === key) busy.value = false
  }
}
watch([era, enabled], async ([key, ready]) => {
  if (!ready) return
  error.value = false
  series.value = []
  tracked.value = []
  complete.value = false
  busy.value = false
  detailError.value = false
  try {
    const result = await $fetch<Day[]>('/arena-history/' + key + '-podium.json')
    if (era.value !== key) return
    series.value = result
    cursor.value = result.length - 1
  } catch {
    if (era.value === key) error.value = true
  }
})
const choices = computed(() =>
  frequency(series.value.flatMap((d) => d[1].map((r) => r[0]))).map((id) => ({ id, title: id })),
)
function seek(day: string) {
  const index = series.value.findIndex((s) => s[0] === day)
  if (index >= 0) cursor.value = index
}
const options = computed(() => ({
  xAxis: { type: 'time' },
  yAxis: { type: 'value', scale: true },
  series: ['', ...tracked.value].map((name, i) => ({
    type: 'line',
    labelLayout: { hideOverlap: true },
    symbol: 'circle',
    symbolSize: 5,
    lineStyle: { width: i ? 2 : 2.8 },
    itemStyle: { color: palette[i % palette.length] },
    data: series.value.map(([day, rows], index) => {
      const candidates = name ? rows.filter((r) => r[0] === name) : [rows[0]!]
      const r = candidates.length === 1 ? candidates[0] : undefined
      const milestone = !i && r && index > 0 && series.value[index - 1]?.[1][0]?.[0] !== r[0]
      return {
        id: day,
        symbolSize: milestone ? 9 : 4,
        label: milestone
          ? {
              show: true,
              position: index > series.value.length * 0.75 ? 'left' : 'top',
              formatter: r[0],
              color: '#5787e3',
              fontSize: 11,
            }
          : undefined,
        value: [day, r?.[2] ?? null],
        tip: r
          ? day +
            ' · #' +
            r[3] +
            '\n' +
            r[0] +
            '\n' +
            scoreText(r[2]) +
            (r[6] != null ? ' · ' + num(r[6]) + ' 票' : '')
          : '',
      }
    }),
  })),
}))
const current = computed(() => series.value[cursor.value])
</script>
<template>
  <section class="chapter" id="evolution" ref="host">
    <div class="section-head">
      <h2>全球智能演进</h2>
      <div class="controls">
        <select v-model="era" aria-label="历史榜单时期">
          <option v-for="p in eras" :value="p.key">{{ p.start }} — {{ p.end }}</option>
        </select>
        <button v-if="!complete" class="btn" @click="loadRecords" :disabled="busy">
          {{ detailError ? '重试加载' : busy ? '正在读取…' : '追踪模型' }}
        </button>
        <Picker v-else v-model="tracked" label="追踪模型" :options="choices" />
      </div>
    </div>
    <p class="hint">
      Arena · {{ styleControl ? '文本风格控制' : '原始文本榜' }} ·
      {{
        ['Elo', 'Bradley–Terry', '风格控制基准调整后', '频率重加权后'][Number(era.slice(-1))]
      }}。按实际发榜日展示，方法变更分段查看。未上榜或同名有歧义时断线。
    </p>
    <template v-if="current">
      <div class="legend">
        <span v-for="(name, i) in ['当期榜首', ...tracked]"
          ><i :style="{ background: palette[i % palette.length] }" />{{ name }}</span
        >
      </div>
      <ResearchPlot :options="options" @select="seek" />
      <div class="focus-strip">
        <b>{{ current[0] }}</b
        ><input
          class="flex-1"
          type="range"
          min="0"
          :max="series.length - 1"
          v-model.number="cursor"
          aria-label="历史榜单日期"
        />{{ current[2] ?? current[1].length }} 条
      </div>
      <div class="history-podium">
        <div v-for="r in current[1].slice(0, 3)">
          <small>#{{ r[3] }}</small> <b>{{ r[0] }}</b> {{ scoreText(r[2]) }}
        </div>
      </div>
      <details
        :key="era"
        class="fold"
        @toggle="($event.target as HTMLDetailsElement).open && loadRecords()"
      >
        <summary>当期完整榜单</summary>
        <button class="blue" v-if="detailError" @click="loadRecords">加载失败，重试</button>
        <p v-else-if="!complete">读取本时期的完整记录…</p>
        <div v-else class="scroll">
          <table>
            <thead>
              <tr>
                <th>原榜</th>
                <th>受测模型</th>
                <th>开发者</th>
                <th>评分</th>
                <th>区间</th>
                <th>票数</th>
                <th>许可</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in current[1]">
                <td>{{ r[3] }}</td>
                <td>{{ r[0] }}</td>
                <td>{{ r[1] }}</td>
                <td>{{ scoreText(r[2]) }}</td>
                <td>{{ r[4] == null ? '—' : scoreText(r[4]) + ' – ' + scoreText(r[5]!) }}</td>
                <td>{{ r[6] == null ? '—' : num(r[6]) }}</td>
                <td>{{ r[7] }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </details>
    </template>
    <p class="empty" v-else>{{ error ? '历史榜单加载失败' : '加载历史榜单…' }}</p>
    <p class="credit">
      <a :href="credits.arena[1]">Arena Leaderboard Dataset ↗</a> CC BY 4.0 ·
      仅比较同一口径下的发布记录
    </p>
  </section>
</template>

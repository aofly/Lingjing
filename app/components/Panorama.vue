<script setup lang="ts">
import flags from '../../generated/flags.json'
const flag = (brand: string) => (flags as Record<string, string>)[brand]
const primaryMetrics = [
  arenaMain,
  'text',
  'text_style_control/chinese',
  'text_style_control/coding',
  'text_style_control/math',
  'vision_style_control',
  'webdev',
  'search',
  'agent',
  'text_to_image',
]
const arenaMetric = ref(arenaMain)
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  SlidersHorizontal,
  RotateCcw,
} from 'lucide-vue-next'
function step(e: KeyboardEvent, dir: number) {
  const item = e.currentTarget as HTMLElement
  const next = (
    dir > 0 ? item.nextElementSibling : item.previousElementSibling
  ) as HTMLElement | null
  next?.focus()
  hover.value = ''
}
const props = defineProps<{ full?: boolean }>()
const route = useRoute()
const source = ref<Board>(preferredBoard),
  revision = ref(''),
  metric = ref('ECI')
const info = computed(() => manifest[source.value])
const snapshot = computed(() => info.value.history.find((s) => s.revision === revision.value))
const url = computed(() =>
  source.value === 'arena' && arenaMetric.value !== arenaMain
    ? '/arena/' + arenaMetric.value.replace('/', '--') + '.json'
    : snapshot.value
      ? '/history/' + source.value + '/' + snapshot.value.revision + '.json'
      : '/' + source.value + '.json',
)
const raw = shallowRef<Score[]>([]),
  pending = ref(true),
  error = ref(false)
const selectedBrands = ref<string[]>([]),
  selectedModels = ref<string[]>([])
const view = ref('top'),
  country = ref(''),
  before = ref(''),
  weights = ref('')
const focus = ref(''),
  hover = ref(''),
  zoom = ref(1),
  amplify = ref(false)
const scroller = ref<HTMLElement>(),
  chart = ref<HTMLElement>()
const height = ref(270),
  width = ref(1080)
const metricsList = computed(() =>
  source.value === 'arena'
    ? distinct([...primaryMetrics, ...(props.full ? info.value.metrics || [] : [])]).filter((k) =>
        info.value.metrics?.includes(k),
      )
    : distinct(raw.value.flatMap((r) => Object.keys(r.scores))),
)
function setMetric(e: Event) {
  const next = (e.target as HTMLSelectElement).value
  if (source.value === 'arena') {
    arenaMetric.value = next
    reset()
  } else metric.value = next
}
const barText = (v: number) =>
  source.value === 'arena' && Math.abs(v) >= 100 ? String(Math.round(v)) : String(+v.toPrecision(3))

const brands = computed(() =>
  frequency(raw.value.map((r) => r.brand)).map((id) => ({ id, title: id })),
)
const choices = computed(() => raw.value.map((r) => ({ id: pointId(r), title: r.name })))
const shared = computed(() => ({
  path: '/rankings',
  query: {
    source: source.value,
    view: view.value,
    metric: metric.value,
    brand: selectedBrands.value,
    model: selectedModels.value,
    country: country.value || undefined,
    to: before.value || undefined,
    weight: weights.value || undefined,
    snapshot: revision.value || undefined,
  },
}))
const router = useRouter(),
  { notify } = useLibrary()
async function share() {
  const url = location.origin + router.resolve(shared.value).href
  try {
    await navigator.clipboard.writeText(url)
    notify('评测链接已复制')
  } catch {
    window.prompt('复制链接', url)
  }
}
const rows = computed(() =>
  raw.value
    .filter(
      (r) =>
        r.scores[metric.value] != null &&
        (!country.value ||
          splitList(byId.get(r.model || '')?.country || '').includes(country.value)) &&
        (!before.value || (r.date && r.date <= before.value)) &&
        (!weights.value || (r.weight || byId.get(r.model || '')?.weight) === weights.value) &&
        (!selectedBrands.value.length || selectedBrands.value.includes(r.brand)) &&
        (!selectedModels.value.length || selectedModels.value.includes(pointId(r))),
    )
    .sort((a, b) =>
      source.value === 'arena'
        ? a.ranks![metric.value]! - b.ranks![metric.value]!
        : b.scores[metric.value]! - a.scores[metric.value]! || a.name.localeCompare(b.name),
    ),
)
const plotted = computed(() => {
  if (selectedModels.value.length || view.value === 'all') return rows.value
  if (view.value === 'top') return rows.value.slice(0, 30)
  const pick = new Map<string, Score>()
  for (const r of rows.value) {
    if (!r.brand || (view.value === 'latest' && !r.date)) continue
    const prev = pick.get(r.brand)
    if (!prev || (view.value === 'latest' && prev.date < r.date)) pick.set(r.brand, r)
  }
  return rows.value.filter((r) => pick.get(r.brand) === r)
})
const activeRow = computed(
  () => plotted.value.find((r) => pointId(r) === (hover.value || focus.value)) || plotted.value[0],
)
const extent = computed(() => {
  const values = plotted.value.map((r) => r.scores[metric.value]!)
  const high = Math.max(...values),
    low = Math.min(...values)
  const step = (high - low || Math.abs(high) || 1) * 0.12
  const floor = amplify.value ? low - step : Math.min(0, low)
  const rough = (high + step - floor) / 5
  const base = 10 ** Math.floor(Math.log10(rough))
  const tick =
    ([1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find((x) => x * base >= rough) || 10) * base
  const bottom = Math.floor(floor / tick) * tick
  const top = Math.ceil((high + step * 0.45) / tick) * tick
  const ticks = Array.from(
    { length: 1 + Math.round((top - bottom) / tick) },
    (_, i) => top - i * tick,
  )
  return { top, bottom, ticks }
})
const fraction = (v: number) => (v - extent.value.bottom) / (extent.value.top - extent.value.bottom)
const cell = computed(
  () =>
    Math.min(78, Math.max(35, (width.value - 46) / Math.min(30, plotted.value.length || 1))) *
    zoom.value,
)
function reset() {
  selectedBrands.value = []
  selectedModels.value = []
  country.value = ''
  weights.value = ''
  before.value = ''
  zoom.value = 1
  amplify.value = false
}
function slide(dir: number) {
  scroller.value?.scrollBy({ left: dir * width.value * 0.68, behavior: 'smooth' })
}
let observer: ResizeObserver,
  request = 0
async function load() {
  const id = ++request
  pending.value = true
  error.value = false
  raw.value = []
  try {
    if (info.value.count) {
      const records = await $fetch<Score[]>(url.value)
      if (id !== request) return
      raw.value = records
      const preferred =
        source.value === 'arena'
          ? arenaMetric.value
          : source.value === 'aa'
            ? 'artificial_analysis_intelligence_index'
            : 'ECI'
      metric.value = metricsList.value.includes(preferred) ? preferred : metricsList.value[0] || ''
    }
  } catch {
    if (id === request) error.value = true
  } finally {
    if (id === request) pending.value = false
  }
}
watch(source, () => {
  revision.value = ''
  arenaMetric.value = arenaMain
  view.value = 'top'
  reset()
})
let mounted = false
watch(url, () => {
  if (mounted) load()
})
watch(plotted, () => {
  focus.value = ''
  hover.value = ''
  if (scroller.value) scroller.value.scrollLeft = 0
})
onMounted(async () => {
  const q = props.full ? route.query : {}
  if (boards.includes(q.source as Board)) source.value = q.source as Board
  await nextTick()
  if (source.value === 'arena' && info.value.metrics?.includes(String(q.metric)))
    arenaMetric.value = String(q.metric)
  if (info.value.history.some((h) => h.revision === q.snapshot)) revision.value = String(q.snapshot)
  await nextTick()
  mounted = true
  await load()
  if (['all', 'latest', 'best', 'top'].includes(String(q.view))) view.value = String(q.view)
  if (metricsList.value.includes(String(q.metric))) metric.value = String(q.metric)
  if (['Yes', 'No'].includes(String(q.weight))) weights.value = String(q.weight)
  country.value = String(q.country || '')
  before.value = String(q.to || '')
  const values = (value: unknown) => (Array.isArray(value) ? value.map(String) : [String(value)])
  selectedBrands.value = brands.value.filter((b) => values(q.brand).includes(b.id)).map((b) => b.id)
  selectedModels.value = choices.value
    .filter((m) => values(q.model).includes(m.id))
    .map((m) => m.id)
  if (!chart.value) return
  if (route.hash === '#evolution')
    nextTick(() => document.querySelector('#evolution')?.scrollIntoView())
  observer = new ResizeObserver(([b]) => {
    width.value = b!.contentRect.width
    height.value = width.value < 600 ? 230 : 278
  })
  observer.observe(chart.value!)
})
onBeforeUnmount(() => observer?.disconnect())
function selectRow(r: Score) {
  focus.value = pointId(r)
  hover.value = ''
}
</script>
<template>
  <div ref="chart">
    <section id="panorama" class="chapter">
      <div class="section-head">
        <h2>全球模型能力全景</h2>
        <div class="sources switcher">
          <button v-for="k in boards" :key="k" :aria-pressed="k === source" @click="source = k">
            {{ k === 'eci' ? 'Epoch AI' : k === 'aa' ? 'Artificial Analysis' : 'Arena' }}
          </button>
        </div>
        <NuxtLink v-if="!full" :to="shared">完整评测 <ArrowRight /></NuxtLink
        ><button v-else class="blue ml-auto" @click="share">分享视图 ↗</button>
      </div>
      <div v-if="!info.count" class="notice panel">
        <h3>{{ credits[source][0] }}</h3>
        <p>{{ info.message }}。{{ credits[source][3] }}</p>
        <a class="blue" :href="credits[source][1]" target="_blank" rel="noopener">前往官方来源 ↗</a>
      </div>
      <div v-else-if="error" class="empty">
        评测加载失败 <button class="btn" @click="load">重试</button>
      </div>
      <div v-else-if="pending" class="empty">加载评测…</div>
      <template v-else>
        <div class="controls">
          <select :value="metric" @change="setMetric" aria-label="评测指标">
            <option v-for="k in metricsList" :value="k">{{ metricTitle(k) }}</option>
          </select>
          <select v-model="view" aria-label="展示范围" :disabled="!!selectedModels.length">
            <option value="top">全球前 30</option>
            <option value="best">各厂商最强</option>
            <option value="latest">各厂商最新</option>
            <option value="all">全部模型</option>
          </select>
          <Picker v-model="selectedBrands" label="厂商" :options="brands" />
          <Picker v-if="full" v-model="selectedModels" label="自选模型" :options="choices" />
          <select v-model="weights" aria-label="权重状态">
            <option value="">全部</option>
            <option value="Yes">开源及开放权重</option>
            <option value="No">闭源</option>
          </select>
          <select v-if="full && info.history.length" v-model="revision" aria-label="历史评测快照">
            <option value="">最新快照</option>
            <option v-for="s in info.history" :value="s.revision">
              {{ displayTime(s.synced) }} {{ s.version }}
            </option>
          </select>
          <span v-if="source === 'arena' && !manifest.aa.count" class="fallback"
            >AA 暂无可公开数据 · Arena {{ raw[0]?.boardDate }}</span
          >
          <button
            class="bare"
            v-if="full || weights || selectedBrands.length || selectedModels.length || amplify"
            @click="reset"
          >
            <RotateCcw :size="15" />重置
          </button>
        </div>
        <div
          class="legend"
          v-if="country || before || selectedBrands.length || selectedModels.length"
        >
          <button class="chip" v-if="country" @click="country = ''">{{ region(country) }} ×</button>
          <button class="chip" v-if="before" @click="before = ''">发布至 {{ before }} ×</button>
          <button
            v-for="b in selectedBrands"
            class="chip"
            @click="selectedBrands = selectedBrands.filter((v) => v !== b)"
          >
            {{ b }} ×
          </button>
          <button
            v-for="id in selectedModels"
            class="chip"
            @click="selectedModels = selectedModels.filter((v) => v !== id)"
          >
            {{ raw.find((r) => pointId(r) === id)?.name }} ×
          </button>
        </div>
        <div class="chartbar">
          <span
            ><b>{{ metricTitle(metric) }}</b> · {{ plotted.length }} / {{ rows.length }} 款{{
              source === 'eci' && metric !== 'ECI' ? ' · 原始均分' : ''
            }}</span
          >
          <div class="flex items-center gap-3">
            <button :class="{ blue: amplify }" @click="amplify = !amplify">
              {{ amplify ? '恢复纵轴' : '放大差距' }}
            </button>
            <label v-if="full"
              ><SlidersHorizontal :size="15" /><input
                type="range"
                min=".85"
                max="1.9"
                step=".05"
                v-model.number="zoom"
                aria-label="柱宽缩放"
            /></label>
            <button
              v-if="cell * plotted.length > width - 45"
              aria-label="上一组"
              @click="slide(-1)"
            >
              <ChevronLeft /></button
            ><button
              v-if="cell * plotted.length > width - 45"
              aria-label="下一组"
              @click="slide(1)"
            >
              <ChevronRight />
            </button>
          </div>
        </div>
        <div
          class="bars"
          v-if="plotted.length"
          :style="{ '--plot': height + 'px', '--cell': cell + 'px' }"
        >
          <div class="yaxis">
            <div v-for="n in extent.ticks" :style="{ top: (1 - fraction(n)) * height + 'px' }">
              <span>{{ scoreText(n) }}</span>
            </div>
          </div>
          <div ref="scroller" class="bar-scroll" @pointerleave="hover = ''">
            <button
              class="column"
              v-for="r in plotted"
              :key="pointId(r)"
              @pointerenter="hover = pointId(r)"
              @keydown.right.prevent="step($event, 1)"
              @keydown.left.prevent="step($event, -1)"
              @focus="focus = pointId(r)"
              @click="selectRow(r)"
              :class="{ lit: activeRow === r }"
              :style="{ '--hue': hue(r.brand) }"
              :title="r.name + ' · ' + r.org + ' · ' + r.date"
            >
              <div class="shaft">
                <div
                  class="bar"
                  :style="{ height: Math.max(0.5, fraction(r.scores[metric]!) * 100) + '%' }"
                >
                  <strong>{{ barText(r.scores[metric]!) }}</strong>
                </div>
              </div>
              <Logo :model="r" /><img
                class="flag"
                v-if="flag(r.brand)"
                :src="'/flags/' + flag(r.brand) + '.svg'"
                :alt="flag(r.brand)"
              /><span v-else class="flag"></span><span class="barlabel">{{ r.name }}</span>
            </button>
          </div>
        </div>
        <div v-else class="empty">
          没有符合条件的评分 <button class="btn" @click="reset">清除筛选</button>
        </div>
        <div v-if="activeRow" class="focus-strip">
          <Logo :model="activeRow" /><strong>{{ activeRow.name }}</strong
          ><span class="swatch" :style="{ background: hue(activeRow.brand) }"></span
          ><span>{{ activeRow.brand || '厂商未披露' }}</span
          ><span>{{ activeRow.date || '日期未披露' }}</span>
          <b class="blue">{{ scoreText(activeRow.scores[metric]) }}</b>
          <span v-if="activeRow.ci && (metric === 'ECI' || source === 'arena')"
            >{{ source === 'arena' ? '置信区间' : '可信区间' }}
            {{ activeRow.ci.map(scoreText).join(' – ') }}</span
          >
          <span v-if="activeRow.votes != null"
            >{{ num(activeRow.votes) }}
            {{
              metric.startsWith('agent')
                ? activeRow.sessions === activeRow.votes
                  ? '会话'
                  : '次观测'
                : '票'
            }}
            · 原榜 #{{ activeRow.ranks?.[metric] }}</span
          >
          <span v-if="activeRow.runs[metric]"
            >{{ activeRow.runs[metric]?.version }} · 实测
            {{ displayTime(activeRow.runs[metric]?.started) }}</span
          >
          <NuxtLink class="blue ml-auto" v-if="activeRow.model" :to="'/model/' + activeRow.model"
            >模型档案 ↗</NuxtLink
          ><span v-else>未关联档案</span>
        </div>
        <p class="hint">
          旗帜表示开发者归属，同色表示同一厂商。{{
            source === 'arena' ? '按官方名次排列，柱顶大分值取整。' : '联合开发按首个署名分组。'
          }}{{ amplify ? '纵轴已截断。' : '' }}
        </p>
      </template>
      <Credit :source="source" :snapshot="snapshot" :board-date="raw[0]?.boardDate" />
    </section>
    <template v-if="raw.length">
      <ArenaHistory
        v-if="source === 'arena' && ['text', arenaMain].includes(metric)"
        :style-control="metric === arenaMain"
      />
      <Evolution v-else :rows="rows" :metric="metric" :source="source" :snapshot="snapshot" />
      <PricePlot :rows="rows" :source="source" :metric="metric" />
      <section class="chapter" v-if="full">
        <div class="section-head">
          <h2>评测明细</h2>
          <span class="muted"
            >{{ rows.length }} 条 · {{ source === 'arena' ? '上游名次' : '当前指标降序' }}</span
          ><label>发布至 <input v-model="before" type="date" aria-label="发布截止" /></label>
        </div>
        <div class="scroll">
          <table>
            <thead>
              <tr>
                <th>序位</th>
                <th>受测模型</th>
                <th>{{ metricTitle(metric) }}</th>
                <th>模型日期</th>
                <th>厂商</th>
                <th>版本与实测时间 / 区间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, i) in rows" :key="pointId(r)">
                <td>{{ r.ranks?.[metric] || i + 1 }}</td>
                <td>
                  <NuxtLink v-if="r.model" :to="'/model/' + r.model">{{ r.name }} ↗</NuxtLink
                  ><span v-else>{{ r.name }}</span>
                </td>
                <td>
                  <b>{{ scoreText(r.scores[metric]) }}</b>
                </td>
                <td>{{ r.date || '—' }}</td>
                <td>{{ r.org || '—' }}</td>
                <td>
                  {{
                    r.runs[metric]
                      ? r.runs[metric]!.version + ' · ' + displayTime(r.runs[metric]!.started)
                      : r.ci?.map(scoreText).join(' – ') || '—'
                  }}
                  <small v-if="r.boardDate">
                    · {{ r.boardDate }} · {{ r.votes == null ? '—' : num(r.votes) }}
                    {{ metric.startsWith('agent') ? '次观测或会话' : '票' }} ·
                    {{ r.license }}</small
                  >
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <Credit :source="source" :snapshot="snapshot" :board-date="raw[0]?.boardDate" />
      </section>
    </template>
  </div>
</template>

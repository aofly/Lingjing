<script setup lang="ts">
import {
  Info,
  Link2,
  Maximize,
  Minimize,
  ChevronDown,
  Plus,
  Check,
  X,
  Search,
  Table2,
  ChartNoAxesCombined,
  ChartScatter,
  MoveUp,
  MoveRight,
  RotateCcw,
} from 'lucide-vue-next'
import {
  cohort,
  officialDots as officialEvents,
  project,
  brandColor,
  popular,
  dayOf,
  isoDay,
  type Dot,
  type Axis,
} from '~/utils/panorama'
const { notify, selection, compare } = useLibrary()
const route = useRoute()
const scope = ref<'flag' | 'all' | 'custom'>('flag')
const x = ref<Exclude<Axis, 'domain'>>('date'),
  y = ref<Exclude<Axis, 'date'>>('eci')
const official = computed(() => y.value === 'domain')
const coverage = Object.fromEntries(
  indicatorKeys.map((k) => [k, epochData.filter((e) => reading(e, k) !== undefined).length]),
)
const sourceData = computed(() => (official.value ? officialEvents : cohort))
const bounds = computed(() => {
  const ds = sourceData.value.map((d) => d.day)
  return [Math.min(...ds), Math.max(...ds)] as [number, number]
})
const from = ref(bounds.value[1] - 730),
  to = ref(bounds.value[1]),
  cut = ref(to.value)
const table = ref(false),
  lines = ref(true),
  wide = ref(false),
  openOnly = ref(false)
const focus = ref(''),
  highlight = ref(''),
  criteria = ref<string[]>([])
const brush = ref<{ restart: () => void; pause: () => void }>()
const filterTab = ref<'品牌' | '系列' | '模型'>('品牌')
const panel = ref<HTMLDialogElement>()
const dialogMode = ref<'pick' | 'info' | 'share'>('pick')
const search = ref(''),
  draft = ref<string[]>([]),
  url = ref('')
const model = (d: Dot) => byId.get(d.id)!
const unique = (d: Dot[]) => new Set(d.map((p) => p.brand)).size
const allBrands = computed(() => unique(sourceData.value))
const matches = (d: Dot, keys: string[]) =>
  keys.includes('b:' + d.brand) || keys.includes('s:' + d.series) || keys.includes('m:' + d.id)
const filtered = computed(() =>
  sourceData.value.filter(
    (d) => (!openOnly.value || d.open) && (scope.value !== 'custom' || matches(d, criteria.value)),
  ),
)
const group = computed(() =>
  scope.value === 'custom' &&
  (criteria.value.every((k) => k.startsWith('s:')) || unique(filtered.value) === 1)
    ? 'series'
    : 'brand',
)
const projected = computed(() =>
  project(filtered.value, x.value, y.value, scope.value === 'flag', group.value),
)
const data = computed(() => projected.value.filter((p) => from.value <= p.day && p.day <= to.value))
const visible = computed(() => data.value.filter((p) => p.day <= cut.value))
const sorted = computed(() =>
  visible.value.slice().sort((a, b) => (official.value ? b.day - a.day : b.vy - a.vy)),
)
const legends = computed(() => {
  const map = new Map(visible.value.map((d) => [d[group.value], d]))
  const names = [...new Set([...popular, ...map.keys()])]
  return names.flatMap((k) => map.get(k) ?? [])
})
const customTitle = computed(() =>
  criteria.value.map((k) => (k.startsWith('m:') ? byId.get(k.slice(2))?.name : k.slice(2))).join('、'),
)
const options = computed(() => {
  const tab = filterTab.value,
    q = search.value
      .toLowerCase()
      .trim()
      .replace(/[\s.-]/g, '')
  const opts = new Map<string, { key: string; label: string; d: Dot; count: number }>()
  for (const d of sourceData.value) {
    const key = tab === '品牌' ? 'b:' + d.brand : tab === '系列' ? 's:' + d.series : 'm:' + d.id
    const label = tab === '模型' ? d.name : key.slice(2)
    if (
      ![d.name, d.brand, d.series, d.id, model(d).provider]
        .join(' ')
        .toLowerCase()
        .replace(/[\s.-]/g, '')
        .includes(q)
    )
      continue
    if (!opts.has(key)) opts.set(key, { key, label, d, count: 0 })
    opts.get(key)!.count++
  }
  return [...opts.values()].sort((a, b) =>
    tab === '模型' ? b.d.day - a.d.day : b.count - a.count || a.key.localeCompare(b.key, 'en'),
  )
})
function choose(k: string) {
  draft.value = draft.value.includes(k) ? draft.value.filter((v) => v !== k) : [...draft.value, k]
}
function show(mode: typeof dialogMode.value) {
  brush.value?.pause()
  dialogMode.value = mode
  if (mode === 'pick') {
    search.value = ''
    draft.value = scope.value === 'custom' ? [...criteria.value] : []
  }
  panel.value?.showModal()
}
function range(recent = false) {
  const [a, b] = bounds.value
  to.value = b
  from.value = recent ? Math.max(a, b - 730) : a
  cut.value = b
  brush.value?.restart()
}
function view(v: 'flag' | 'all' | 'custom', keys: string[] = []) {
  scope.value = v
  criteria.value = keys
  focus.value = ''
  highlight.value = ''
  range(v === 'flag')
  lines.value = v !== 'all'
  if (v === 'custom' && projected.value.length) {
    const first = projected.value[0]!.day,
      last = projected.value.at(-1)!.day
    const pad = Math.max(15, Math.round((last - first) * 0.03))
    from.value = Math.max(first - pad, bounds.value[0])
    to.value = Math.min(last + pad, bounds.value[1])
    cut.value = to.value
  }
}
function apply() {
  view('custom', [...draft.value])
  panel.value?.close()
}
function legend(d: Dot) {
  if (group.value === 'brand') isolate(d.brand)
  else if (criteria.value.length === 1 && criteria.value[0] === 's:' + d.series)
    view('custom', ['b:' + d.brand])
  else view('custom', ['s:' + d.series])
}
function isolate(brand: string) {
  const key = 'b:' + brand
  if (scope.value === 'custom' && criteria.value.length === 1 && criteria.value[0] === key) view('all')
  else view('custom', [key])
}
function reset() {
  openOnly.value = false
  x.value = 'date'
  y.value = 'eci'
  table.value = false
  lines.value = true
  view('flag')
}
function changeMetric() {
  if (official.value || x.value === y.value) x.value = 'date'
  if (
    official.value ||
    from.value < bounds.value[0] ||
    to.value > bounds.value[1] ||
    criteria.value.some((k) => !sourceData.value.some((d) => matches(d, [k])))
  ) {
    openOnly.value = false
    view('all')
  } else if (!data.value.length) range()
}
function mode(v: boolean) {
  lines.value = v
  table.value = false
}
function replay() {
  table.value = false
  focus.value = ''
  highlight.value = ''
}
function locate(id: string) {
  table.value = false
  focus.value = id
}
watch(
  [x, y, openOnly, from, to, table],
  () => {
    focus.value = ''
    highlight.value = ''
    brush.value?.restart()
  },
  { flush: 'sync' },
)
watch(focus, (id) => {
  if (id) brush.value?.pause()
})
function key(e: KeyboardEvent) {
  if (panel.value?.open || e.key !== 'Escape') return
  if (focus.value) focus.value = ''
  else wide.value = false
}
watch(wide, (v) => document.documentElement.classList.toggle('map-expanded', v))
async function share() {
  const link = new URL('/', location.origin)
  link.hash = 'panorama'
  for (const [k, v] of Object.entries({
    scope: scope.value,
    x: x.value,
    y: y.value,
    start: isoDay(from.value),
    end: isoDay(cut.value),
    only: openOnly.value ? 'open' : '',
    display: table.value ? 'table' : lines.value ? 'lines' : 'dots',
    focus: focus.value,
    select: criteria.value.join(','),
  }))
    if (v) link.searchParams.set(k, v)
  try {
    await navigator.clipboard.writeText(link.href)
    notify('已复制全景图链接')
  } catch {
    url.value = link.href
    show('share')
  }
}
function restore() {
  // Nuxt restores query parameters after static hydration on a cold visit.
  const q = route.query
  reset()
  if (q.y === 'domain' || indicatorKeys.includes(q.y as Indicator)) y.value = q.y as typeof y.value
  if (!official.value && q.x !== q.y && indicatorKeys.includes(q.x as Indicator))
    x.value = q.x as Indicator
  const item = sourceData.value.find((d) => d.id === q.focus)
  const keys = String(q.select || '')
    .split(',')
    .filter((k) => sourceData.value.some((d) => matches(d, [k])))
  if (q.scope === 'custom' && keys.length) view('custom', keys)
  else if (q.scope === 'all' || official.value) view('all')
  else if (item && !q.scope) view('custom', ['b:' + item.brand])
  openOnly.value = q.only === 'open'
  if (q.display) lines.value = q.display !== 'dots'
  table.value = q.display === 'table'
  const parseDay = (value: unknown) =>
    typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) ? dayOf(value) : NaN
  const a = parseDay(q.start),
    b = parseDay(q.end)
  if (a >= bounds.value[0] && b <= bounds.value[1] && a < b) {
    from.value = a
    to.value = b
    cut.value = b
  }
  if (item && data.value.some((d) => d.id === item.id)) focus.value = item.id
}
onNuxtReady(restore)
watch(
  () => route.query,
  () => {
    if (route.path === '/') restore()
  },
  { flush: 'post' },
)
onMounted(() => window.addEventListener('keydown', key))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', key)
  document.documentElement.classList.remove('map-expanded')
})
</script>
<template>
  <section class="panorama" id="panorama" :class="{ wide }" aria-label="全球模型全景">
    <div class="pan-heading">
      <h2>全球模型全景</h2>
      <span class="pan-count">{{ allBrands }} 个品牌 <i /> {{ sourceData.length }} 款模型</span>
      <div class="pan-tools">
        <button @click="show('info')" aria-label="数据说明"><Info /><span>数据说明</span></button>
        <button @click="share" aria-label="分享全景图" title="复制当前视图链接"><Link2 /></button>
        <button @click="reset" aria-label="重置全景图" title="重置全景图"><RotateCcw /></button>
        <button @click="wide = !wide" :aria-label="wide ? '退出全屏' : '放大全景图'" title="切换全屏">
          <Minimize v-if="wide" /><Maximize v-else />
        </button>
      </div>
    </div>
    <div class="pan-surface">
      <div class="pan-controls">
        <div class="pan-toggle">
          <button v-if="!official" :aria-pressed="scope === 'flag'" @click="view('flag')">
            旗舰演进
          </button>
          <button :aria-pressed="scope === 'all'" @click="view('all')">
            {{ official ? '全部发布' : '全部模型' }}
          </button>
          <button :aria-pressed="scope === 'custom'" @click="show('pick')">
            <Plus />自选{{ scope === 'custom' ? ' · ' + criteria.length : '' }}
          </button>
        </div>
        <div class="axes">
          <label
            ><MoveUp /><span>{{ official ? '官方发布领域' : indicators[y as Indicator][0] }}</span
            ><ChevronDown />
            <select v-model="y" aria-label="纵轴指标" @change="changeMetric">
              <option v-for="k in indicatorKeys" :key="k" :value="k">
                {{ indicators[k][0] }} · {{ coverage[k] }} 款
              </option>
              <option value="domain">官方发布领域 · {{ officialEvents.length }} 款</option>
            </select></label
          >
          <label v-if="!official"
            ><MoveRight /><span>{{ x === 'date' ? '发布时间' : indicators[x][0] }}</span
            ><ChevronDown />
            <select v-model="x" aria-label="横轴维度">
              <option value="date">发布时间</option>
              <option v-for="k in indicatorKeys.filter((k) => k !== y)" :key="k" :value="k">
                {{ indicators[k][0] }}
              </option>
            </select></label
          >
        </div>
        <div class="pan-icons">
          <button
            @click="mode(true)"
            v-if="x === 'date' && !official"
            :aria-pressed="lines && !table"
            title="连接同品牌节点"
            aria-label="演进轨迹"
          >
            <ChartNoAxesCombined />
          </button>
          <button
            @click="mode(false)"
            :aria-pressed="(!lines || x !== 'date' || official) && !table"
            title="仅显示观测点"
            aria-label="点阵分布"
          >
            <ChartScatter />
          </button>
          <button @click="table = true" :aria-pressed="table" title="查看所有点" aria-label="数据表">
            <Table2 />
          </button>
        </div>
      </div>
      <div v-if="scope === 'custom' || openOnly" class="pan-custom">
        <button v-if="scope === 'custom'" @click="show('pick')" :title="customTitle">
          {{ customTitle }}
        </button>
        <button v-if="openOnly" @click="openOnly = false">开放权重 <X /></button>
        <button @click="reset">清除筛选</button>
      </div>
      <div class="plot-meta">
        <span
          >{{
            official
              ? '按官方资料记录发布、预览与更新'
              : y === 'eci'
                ? 'Epoch Capabilities Index'
                : indicators[y as Indicator][1].split(' · ')[0] + ' · 原始均分'
          }}{{ !official && scope === 'flag' ? ' · 各品牌新高' : '' }}</span
        >
        <span v-if="!table && x === 'date' && !official" class="cursor-hint"
          >指向空白处看同期表现，点击节点看详情</span
        >
        <button @click="table = !table">
          {{ visible.length }} 个节点{{ table ? ' · 返回图中' : '' }}
        </button>
      </div>
      <AtlasPlot
        v-if="!table"
        :data="data"
        :x="x"
        :y="y"
        :from="from"
        :to="to"
        :cut="cut"
        :lines="lines"
        :group="group"
        :highlight="highlight"
        v-model:focus="focus"
        @isolate="isolate"
      />
      <div v-else class="chart-stage data-grid">
        <div class="data-line">
          <span>模型</span><span>{{ official ? '官方' : 'Epoch' }}日期</span
          ><span v-if="x !== 'date'">{{ indicators[x][0] }}</span
          ><span>{{ official ? '领域' : indicators[y as Indicator][0] }}</span
          ><span>对比</span>
        </div>
        <div v-for="d in sorted" :key="d.id" class="data-line">
          <button @click="locate(d.id)" title="在图中定位">
            <Logo :model="model(d)" />{{ d.name }}
          </button>
          <span>{{ d.date }}</span><span v-if="x !== 'date'">{{ metricText(d.entry, x) }}</span>
          <b>{{ official ? domains[d.domain] : metricText(d.entry, y as Indicator) }}</b>
          <button @click="compare(d.id)" :aria-label="'对比 ' + d.name">
            <Check v-if="selection.includes(d.id)" /><Plus v-else />
          </button>
        </div>
        <p v-if="!visible.length" class="text-center muted mt-8">当前范围没有可比记录</p>
      </div>
      <div class="legend-strip">
        <div>
          <button
            v-for="d in legends"
            :key="d[group]"
            @mouseenter="highlight = d[group]"
            @mouseleave="highlight = ''"
            @click="legend(d)"
            :title="'查看 ' + d[group] + ' 的全部版本'"
          >
            <i :style="{ background: brandColor(d[group]) }" />{{ d[group] }}
          </button>
        </div>
        <button @click="show('pick')">选择品牌 <Plus /></button>
      </div>
      <AtlasRange
        ref="brush"
        v-model:from="from"
        v-model:to="to"
        v-model:cut="cut"
        :bounds="bounds"
        :data="projected"
        @play="replay"
      />
    </div>
    <div class="pan-note">
      <span v-if="!official"
        >数据来自 <a href="https://epoch.ai/eci" target="_blank" rel="noopener">Epoch AI ↗</a> ·
        {{ epochDay }} 快照，按模型发布日期回看，非当时榜单。</span
      >
      <span v-else>仅收录可追溯的官方事件，各领域独立排列。</span>
      <label><input type="checkbox" v-model="openOnly" /> 仅开放权重</label>
    </div>
    <dialog ref="panel" class="panel pan-dialog" aria-label="全景设置">
      <div class="flex items-center justify-between">
        <h3>
          {{
            dialogMode === 'info'
              ? '如何读懂全景图'
              : dialogMode === 'pick'
                ? '自选观察范围'
                : '复制当前视图链接'
          }}
        </h3>
        <button @click="panel?.close()" aria-label="关闭"><X /></button>
      </div>
      <template v-if="dialogMode === 'pick'">
        <div class="pan-toggle">
          <button
            v-for="t in ['品牌', '系列', '模型'] as const"
            :key="t"
            :aria-pressed="filterTab === t"
            @click="filterTab = t"
          >
            {{ t }}
          </button>
        </div>
        <label class="search flex items-center"
          ><Search /><input v-model="search" placeholder="搜索品牌、系列或模型" type="search"
        /></label>
        <div class="pick-list">
          <button
            v-for="o in options"
            :key="o.key"
            :aria-pressed="draft.includes(o.key)"
            @click="choose(o.key)"
          >
            <Logo :model="model(o.d)" />{{ o.label
            }}<small>{{ filterTab === '模型' ? o.d.date : o.count + ' 款' }}</small
            ><Check v-if="draft.includes(o.key)" /><Plus v-else />
          </button>
          <p v-if="!options.length">没有匹配的记录</p>
        </div>
        <div class="flex items-center justify-between gap-2 mt-4">
          <button @click="draft = []">清空 · 已选 {{ draft.length }} 项</button
          ><button class="btn primary" :disabled="!draft.length" @click="apply">查看所选模型</button>
        </div>
        <p>可跨栏多选，合并展示。单个品牌或按系列选择时，轨迹连接同系列版本。</p>
      </template>
      <template v-else-if="dialogMode === 'info'">
        <p v-if="!official">
          <b>纵轴 · {{ indicators[y as Indicator][0] }}</b
          ><br />{{ indicators[y as Indicator][1] }}。{{
            y === 'eci'
              ? '指数不是百分比，估计区间重叠时不宜断言高下。'
              : '展示 Epoch 对指定版本的原始均分 × 100。'
          }}
        </p>
        <p v-if="x !== 'date'">
          <b>横轴 · {{ indicators[x][0] }}</b
          ><br />{{ indicators[x][1] }}。仅保留两项都有成绩的模型，受测配置可能不同。
        </p>
        <p>
          旗舰演进保留每个品牌在当前指标上首次达到新高的节点，同日取最高分。先按筛选条件计算纪录，再截取时间。全部模型展示该指标有成绩的所有版本，缺失不记零。
        </p>
        <p>
          在图中空白处点按，可查看这一时点以前各品牌在图中的最高分。点击品牌查看历代版本，点击节点查看分数和详情。线段只连接观测点，不推算期间成绩。拖动底部两端选择时段，柱高代表模型数量。切换数据表可定位重叠点。
        </p>
        <p>
          回放按 Epoch
          记录的模型日期排列同一快照中的成绩，不代表当日已公开。选择「官方发布领域」可查看图像、视频、语音与科学模型的官方节点。
        </p>
        <NuxtLink class="blue" to="/about#epoch">查看评测口径、数据授权与来源 →</NuxtLink>
      </template>
      <input
        v-else
        :value="url"
        readonly
        @focus="($event.target as HTMLInputElement).select()"
        class="search w-full mt-5"
        aria-label="分享链接"
      />
    </dialog>
  </section>
</template>

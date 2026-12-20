<script setup lang="ts">
import { ArrowUpRight, Search, X } from 'lucide-vue-next'
const props = defineProps<{ area: Area; initial?: string; entity?: string; country?: string }>()
const choices = computed(() => areaMetrics(props.area))
const metric = ref(choices.value.find((m) => m.id === props.initial) || choices.value[0]!)
const query = ref(props.country || '')
const picked = ref<string[]>([])
const active = ref(props.entity || '')
const limit = ref(12)
const { data, error, status, refresh } = await useLazyFetch<Point[]>(
  () => '/research/' + metric.value.id + '.json',
  { server: false, deep: false },
)
const records = computed(() => (status.value === 'success' ? data.value || [] : []))
const grouped = computed(() => {
  const map = new Map<string, Point[]>()
  for (const p of records.value) {
    if (!map.has(p[0])) map.set(p[0], [])
    map.get(p[0])!.push(p)
  }
  return map
})
const latest = computed(() =>
  [...grouped.value.values()].map((list) => list.at(-1)!).sort((a, b) => b[2] - a[2]),
)
const filtered = computed(() =>
  latest.value.filter(([name, , , d]) =>
    [name, d.org, d.owner, d.users, d.country, d.hardware, region(d.country || '')]
      .join(' ')
      .toLowerCase()
      .includes(query.value.trim().toLowerCase()),
  ),
)
const current = computed(() => grouped.value.get(active.value)?.at(-1))
const lines = computed(() =>
  picked.value.length ? picked.value : filtered.value.slice(0, 5).map((p) => p[0]),
)
const value = (v: number) => displayValue(v, metric.value.unit)
const caption = (name: string) => (metric.value.id === 'trade' ? region(name) : name)
const color = (name: string) => {
  if (metric.value.id === 'clusters') return '#4178df'
  const org = grouped.value.get(name)?.[0]?.[3].brand
  if (org && !['owners'].includes(metric.value.id)) return hue(org)
  return palette[
    Math.max(
      0,
      latest.value.findIndex((p) => p[0] === name),
    ) % palette.length
  ]!
}
const makers = computed(() => distinct(filtered.value.flatMap((p) => p[3].brand || [])))
const references = computed(
  () => current.value?.[3].url?.split(/\s+/).filter((u) => u.startsWith('https://')) || [],
)
function dot([name, day, v, attrs]: Point) {
  return {
    id: name,
    value: [day, v],
    itemStyle: { color: color(name) },
    tip:
      caption(name) +
      '\n' +
      day +
      '  ·  ' +
      value(v) +
      (attrs.low && attrs.high
        ? '\n区间 ' + compact(+attrs.low) + ' – ' + compact(+attrs.high)
        : ''),
  }
}
const options = computed(() => {
  const { kind, unit } = metric.value
  const yAxis = {
    type: 'value',
    axisLabel: { formatter: (v: number) => (unit === '%' ? v + '%' : compact(v)) },
  }
  if (kind === 'bar')
    return {
      xAxis: { type: 'category', data: filtered.value.map((p) => p[0]), axisLabel: { rotate: 25 } },
      yAxis,
      dataZoom: [],
      series: [
        {
          type: 'bar',
          barMaxWidth: 48,
          data: filtered.value.map((p) => ({ ...dot(p), value: p[2] })),
        },
      ],
    }
  if (kind === 'scatter')
    return {
      xAxis: { type: 'time', min: metric.value.start, max: metric.value.end },
      yAxis: { ...yAxis, type: 'log' },
      series: [
        {
          type: 'scatter',
          symbolSize: 11,
          data: filtered.value
            .filter((p) => p[2] > 0)
            .map((p) => {
              const d = dot(p)
              if (p[0] !== active.value) return d
              return {
                ...d,
                symbolSize: 17,
                itemStyle: { ...d.itemStyle, borderWidth: 2, borderColor: '#4480df' },
                label: {
                  show: true,
                  position: 'top',
                  formatter: p[0],
                  fontSize: 11,
                  color: '#5787e3',
                },
              }
            }),
        },
      ],
    }
  return {
    xAxis: { type: 'time' },
    yAxis,
    series: lines.value.map((name) => {
      const points = grouped.value.get(name) || []
      return {
        type: 'line',
        name,
        step: metric.value.feed === 'centers' ? 'end' : false,
        showSymbol: points.length < 55,
        symbol: 'circle',
        symbolSize: 7,
        lineStyle: { width: 2.3 },
        itemStyle: { color: color(name) },
        data: points.map(dot),
      }
    }),
  }
})
const details: Record<string, string> = {
  org: '组织',
  country: '所在地区',
  owner: '所有者',
  users: '使用者',
  hardware: '硬件（当前档案）',
  quantity: '主要芯片数',
  address: '地址',
  confidence: '可信度',
  report: '报告日',
  source: '资料类型',
  sample: '样本数',
  kind: '类型',
  tdp: 'TDP · W',
  memory: '内存 · GB',
}
const translate: Record<string, string> = {
  'Company disclosure': '公司披露',
  'Media report': '媒体报道',
  Likely: '较可能',
  Confirmed: '已确认',
  Confident: '较高',
  Speculative: '推测',
}
function pretty(k: string, v: string) {
  if (k === 'country') return region(v)
  if (k === 'memory') return compact(+v / 1e9)
  return (
    translate[v] ||
    v
      .replaceAll('#confident', '（较高把握）')
      .replaceAll('#speculative', '（推测）')
      .replaceAll('#likely', '（较可能）')
  )
}
const layout = ref<HTMLElement>()
function inspect(name: string) {
  choose(name)
  layout.value?.scrollIntoView({ block: 'center' })
}
function choose(name: string) {
  active.value = name
  if (metric.value.kind === 'line' && !lines.value.includes(name))
    picked.value = [name, ...lines.value.slice(0, 4)]
}
function toggle(name: string) {
  const next = new Set(lines.value)
  if (next.has(name)) next.delete(name)
  else next.add(name)
  picked.value = [...next].slice(-6)
}
function switchMetric(m: typeof metric.value) {
  metric.value = m
  query.value = ''
  picked.value = []
  active.value = ''
  limit.value = 12
}
watch(query, () => {
  limit.value = 12
  picked.value = []
})
watch(latest, (rows) => {
  if (active.value && !current.value) {
    const match = rows.find((p) => p[3].brand === active.value)
    if (match) active.value = match[0]
  }
  if (current.value) choose(active.value)
})
const peers = computed(() =>
  models.filter((m) => current.value?.[3].brand && m.brand === current.value[3].brand).slice(0, 4),
)
</script>
<template>
  <section class="study">
    <div class="indicator-tabs" aria-label="研究指标">
      <button v-for="m in choices" :aria-pressed="metric.id === m.id" @click="switchMetric(m)">
        {{ m.title }}
      </button>
    </div>
    <div class="section-head">
      <h2>{{ metric.title }}</h2>
      <span class="muted"
        >{{ metric.start }} — {{ metric.end }} · {{ metric.unit
        }}{{ metric.kind === 'scatter' ? ' · 对数纵轴' : '' }}</span
      >
    </div>
    <p class="hint">{{ metric.note }}</p>
    <div v-if="error" class="empty">
      暂时无法读取数据 <button class="btn" @click="refresh()">重试</button>
    </div>
    <div v-else-if="!latest.length" class="empty">正在加载…</div>
    <template v-else>
      <div class="study-layout" ref="layout">
        <div>
          <p v-if="active && !current" class="hint">
            当前指标没有该对象的确切记录。可切换指标或从目录选择其他对象。
          </p>
          <div class="legend" v-if="metric.kind === 'line'">
            <button v-for="name in lines" @click="choose(name)">
              <i :style="{ background: color(name) }" />{{ caption(name) }}
            </button>
            <button v-if="picked.length" class="blue" @click="picked = []">恢复默认</button>
          </div>
          <div class="legend" v-if="metric.kind === 'scatter' && makers.length">
            <span v-for="name in makers"><i :style="{ background: hue(name) }" />{{ name }}</span>
          </div>
          <ResearchPlot v-if="filtered.length" :options="options" @select="choose" />
          <div v-else class="empty">没有匹配项</div>
          <p class="credit">
            <a :href="sourceUrl(metric.page)" target="_blank" rel="noopener">Epoch AI ↗</a> CC BY
            4.0 · {{ num(metric.count) }} 个观测 · 采集 {{ displayTime(metric.captured) }}
          </p>
        </div>
        <div class="study-panel" v-if="current">
          <button class="float-right" aria-label="关闭详情" @click="active = ''">
            <X :size="18" />
          </button>
          <small>{{ current[1] }} · 最近记录</small>
          <h3>{{ caption(current[0]) }}</h3>
          <strong class="big">{{ value(current[2]) }}</strong>
          <p v-if="current[3].low && current[3].high">
            区间 {{ compact(+current[3].low) }} – {{ compact(+current[3].high) }}
          </p>
          <dl>
            <template v-for="(label, k) in details"
              ><template v-if="current[3][k]"
                ><dt>{{ label }}</dt>
                <dd>{{ pretty(k, current[3][k]!) }}</dd></template
              ></template
            >
          </dl>
          <a
            v-for="(url, i) in references"
            :href="url"
            rel="noopener"
            target="_blank"
            class="blue mr-2"
            >资料 {{ i + 1 }} ↗</a
          >
          <div class="legend" v-if="peers.length">
            <NuxtLink v-for="m in peers" :to="detail(m)" class="chip">{{ m.name }}</NuxtLink>
          </div>
          <NuxtLink
            v-if="area === 'industry'"
            :to="{ path: '/compute', query: { q: current[3].org || active } }"
            class="blue"
            >查找关联设施 →</NuxtLink
          >
          <NuxtLink
            v-if="metric.id === 'clusters' && current[3].hardware"
            :to="{
              path: '/hardware',
              query: { entity: current[3].hardware },
            }"
            class="blue"
            >查阅硬件 →</NuxtLink
          >
          <details v-if="grouped.get(active)!.length > 1" class="fold">
            <summary>观测历程</summary>
            <p v-for="p in grouped.get(active)!.slice().reverse()">
              {{ p[1] }} · {{ value(p[2]) }} <small>{{ p[3].event }}</small>
            </p>
          </details>
        </div>
        <div v-else class="study-panel">
          <h3>最新观测</h3>
          <p>按各对象最近一次记录排列</p>
          <button v-for="p in filtered.slice(0, 6)" class="study-leader" @click="choose(p[0])">
            <span
              >{{ caption(p[0]) }}<small>{{ p[1] }}</small></span
            ><b>{{ value(p[2]) }}</b>
            <i
              :style="{
                background: color(p[0]),
                width: (p[2] / (filtered[0]?.[2] || 1)) * 100 + '%',
              }"
            />
          </button>
        </div>
      </div>
      <div class="section-head">
        <h2>研究目录</h2>
        <label class="query"
          ><Search :size="16" /><input
            type="search"
            aria-label="搜索研究对象"
            placeholder="搜索名称、地区或组织"
            v-model="query" /></label
        ><span class="muted"
          >{{ filtered.length }} 项{{ metric.kind === 'line' ? ' · 可选至多六项对比' : '' }}</span
        >
      </div>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th v-if="metric.kind === 'line'">对比</th>
              <th>研究对象</th>
              <th>最近记录</th>
              <th>{{ metric.title }}</th>
              <th>区间 / 来源信息</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="[name, day, n, d] in filtered.slice(0, limit)" :key="name">
              <td v-if="metric.kind === 'line'">
                <input
                  type="checkbox"
                  :aria-label="'对比 ' + name"
                  :checked="lines.includes(name)"
                  @change="toggle(name)"
                />
              </td>
              <td>
                <button class="flex items-center gap-2" @click="inspect(name)">
                  <Logo v-if="d.brand" :model="{ name, brand: d.brand }" />{{ caption(name) }}
                  <ArrowUpRight :size="14" />
                </button>
              </td>
              <td>{{ day }}</td>
              <td>
                <b>{{ value(n) }}</b>
              </td>
              <td>
                {{
                  d.low && d.high
                    ? compact(+d.low) + ' – ' + compact(+d.high)
                    : region(d.country || '') ||
                      d.org ||
                      d.source ||
                      (d.sample ? '样本 ' + d.sample : '—')
                }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <button v-if="limit < filtered.length" class="btn mt-4" @click="limit += 30">查看更多</button>
    </template>
  </section>
</template>

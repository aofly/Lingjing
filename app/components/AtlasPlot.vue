<script setup lang="ts">
import { Plus, Check, ArrowUpRight, X, ChevronLeft, ChevronRight } from 'lucide-vue-next'
import {
  calendar,
  scale,
  placeLabels,
  brandColor,
  isoDay,
  categories,
  type Axis,
  type Point,
  type Datum,
} from '~/utils/panorama'
const props = defineProps<{
  data: Datum[]
  history: Datum[]
  field: string
  restricted: boolean
  singleBrand: boolean
  x: Axis
  y: Axis
  from: number
  to: number
  cut: number
  lines: boolean
  group: 'series' | 'brand'
  highlight: string
}>()
const focus = defineModel<string>('focus', { required: true })
const emit = defineEmits<{ isolate: [brand: string]; peaks: [day: number] }>()
const { compare, selection } = useLibrary()
const root = ref<HTMLElement>()
const canvas = ref<SVGSVGElement>()
const width = ref(1140),
  height = ref(450)
const small = computed(() => width.value < 650)
const docked = computed(() => small.value && !!focus.value)
const lanes = computed(() => {
  if (!props.field) return []
  return [...new Set(props.data.map((p) => p[props.group]))].reverse()
})
const left = computed(() =>
  lanes.value.length
    ? small.value
      ? 100
      : 132
    : props.y === 'domain'
      ? 86
      : small.value
        ? 47
        : 64,
)
const right = computed(() => width.value - (small.value ? 21 : 39))
const bottom = computed(() => height.value - 55)
const grid = computed(() => {
  const n = Math.max(
    2,
    Math.floor(
      (right.value - left.value) / (small.value && props.to - props.from >= 90 ? 65 : 105),
    ),
  )
  const sx =
    props.x === 'date'
      ? calendar(props.from, props.to, n)
      : scale(
          props.data.map((d) => d.vx),
          props.x,
          n,
        )
  const sy = lanes.value.length
    ? { min: -0.5, max: lanes.value.length - 0.5, ticks: lanes.value.map((_, i) => i) }
    : scale(
        props.data.map((d) => d.vy),
        props.y,
        small.value ? 5 : 7,
      )
  const x = (v: number) =>
    left.value + ((v - sx.min) / (sx.max - sx.min)) * (right.value - left.value)
  const y = (v: number) => bottom.value - ((v - sy.min) / (sy.max - sy.min)) * (bottom.value - 36)
  return {
    xs: sx.ticks.map((v) => ({
      pos: x(v),
      label:
        props.x === 'date'
          ? isoDay(v)
              .slice(0, sx.max - sx.min < 90 ? 10 : 7)
              .replaceAll('-', '.')
          : v + (props.x === 'eci' ? '' : '%'),
    })),
    ys: sy.ticks.map((v) => ({
      pos: y(v),
      label:
        props.y === 'domain'
          ? lanes.value[v] || domains[categories[v]!]
          : v + (props.y === 'eci' ? '' : '%'),
    })),
    points: props.data.map((d) => ({
      ...d,
      x: x(d.vx),
      y: y(lanes.value.length ? lanes.value.indexOf(d[props.group]) : d.vy),
    })),
    x,
  }
})
const points = computed(() => grid.value.points.filter((d) => d.day <= props.cut))
const labels = computed(() =>
  placeLabels(
    points.value,
    width.value,
    bottom.value + 22,
    left.value,
    small.value,
    focus.value,
    props.group,
  ),
)
const paths = computed(() => {
  if (!props.lines || props.x !== 'date' || props.y === 'domain') return []
  const groups = new Map<string, Point[]>()
  for (const p of points.value) {
    const k = p[props.group]
    if (!groups.has(k)) groups.set(k, [])
    groups.get(k)!.push(p)
  }
  return Array.from(groups, ([name, group]) => ({
    name,
    brand: group[0]!.brand,
    path: group.map((p) => p.x.toFixed(2) + ',' + p.y.toFixed(2)).join(' '),
  }))
})
const hover = ref('')
const active = computed(() => points.value.find((p) => p.id === (focus.value || hover.value)))
const lit = computed(() => active.value?.[props.group] || props.highlight)
const cursor = ref<number>()
const pinned = ref(false)
const cursorDay = computed(() =>
  cursor.value === undefined
    ? undefined
    : props.from +
      Math.round(
        ((props.to - props.from) * (cursor.value - left.value)) / (right.value - left.value),
      ),
)
const slice = computed(() => {
  if (
    cursor.value === undefined ||
    props.x !== 'date' ||
    props.y === 'domain' ||
    active.value ||
    props.cut !== props.to
  )
    return
  const x = cursor.value
  const day = cursorDay.value!
  const winners = new Map<string, Datum>()
  for (const p of props.history) {
    if (p.day > day) break
    const k = p[props.group]
    if (p.vy > (winners.get(k)?.vy ?? -Infinity)) winners.set(k, p)
  }
  const top = Array.from(winners.values())
    .sort((a, b) => b.vy - a.vy)
    .slice(0, 5)
  const w = Math.min(width.value - 16, small.value ? 214 : 268)
  const position =
    x > width.value / 2 ? Math.max(4, x - w - 14) : Math.min(width.value - w - 4, x + 14)
  return { x, day, top, width: w, left: position, count: winners.size }
})
watch([() => props.data, width, () => props.cut], resetCursor)
let delay: ReturnType<typeof setTimeout>
function resetCursor() {
  clearTimeout(delay)
  cursor.value = undefined
  pinned.value = false
  hover.value = ''
}
function leave() {
  if (!pinned.value) resetCursor()
}
function cursorX(e: MouseEvent) {
  const rect = root.value!.getBoundingClientRect()
  const x = e.clientX - rect.left,
    y = e.clientY - rect.top
  return x >= left.value && x <= right.value && y > 20 && y <= bottom.value + 12 ? x : undefined
}
// Keep exact coordinates. A native selector exposes occluded observations on touch screens.
const nearby = computed(() => {
  const p = active.value
  if (!p || !focus.value) return []
  const radius = small.value ? 22 : 14
  return points.value.filter((q) => Math.hypot(q.x - p.x, q.y - p.y) <= radius)
})
const siblings = computed(() =>
  points.value.filter((p) => active.value && p[props.group] === active.value[props.group]),
)
const at = computed(() => siblings.value.findIndex((p) => p.id === active.value?.id))
const previous = computed(() => siblings.value[at.value - 1])
const delta = computed(() => {
  if (
    !previous.value ||
    !active.value ||
    props.y === 'domain' ||
    previous.value.day === active.value.day ||
    previous.value.series !== active.value.series
  )
    return ''
  const diff = active.value.vy - previous.value.vy
  return (diff > 0 ? '+' : '') + diff.toFixed(2) + (props.y === 'eci' ? '' : ' 个百分点')
})
const tip = computed(() => {
  const p = active.value!
  const w = Math.min(width.value - 12, 302)
  return {
    left:
      Math.min(width.value - w - 6, Math.max(6, p.x + (p.x > width.value / 2 ? -w - 23 : 23))) +
      'px',
    width: w + 'px',
    top: Math.max(4, Math.min(height.value - 300, p.y - 100)) + 'px',
  }
})
function value(d: Datum, k: Axis) {
  if (k === 'domain') return domains[d.domain]
  if (k === 'date') return d.date
  return metricText(d.entry, k)
}
const model = (d: Datum) => byId.get(d.id)!
function hit(event: MouseEvent) {
  const target = (event.target as HTMLElement).closest<HTMLElement>('[data-id]')
  if (target) return target.dataset.id!
  const rect = root.value!.getBoundingClientRect()
  let distance = 'pointerType' in event && event.pointerType === 'touch' ? 26 : 15,
    id = ''
  for (const p of points.value) {
    const dx = event.clientX - rect.left - p.x
    if (Math.abs(dx) >= distance) continue
    const d = Math.hypot(dx, event.clientY - rect.top - p.y)
    if (d < distance) {
      distance = d
      id = p.id
    }
  }
  return id
}
function inspect(event: PointerEvent) {
  if (props.cut !== props.to || focus.value || pinned.value || event.pointerType !== 'mouse') return
  clearTimeout(delay)
  hover.value = hit(event)
  const x = cursorX(event)
  if (hover.value || x === undefined) cursor.value = undefined
  else if (cursor.value !== undefined) cursor.value = x
  else
    delay = setTimeout(() => {
      cursor.value = x
    }, 210)
}
function pin(event: MouseEvent) {
  const wasPinned = pinned.value || focus.value
  resetCursor()
  const id = hit(event)
  if (props.cut === props.to && !wasPinned && !id && props.x === 'date' && props.y !== 'domain') {
    cursor.value = cursorX(event)
    pinned.value = cursor.value !== undefined
  }
  focus.value = focus.value === id ? '' : id
}
function pickWinner(p: Datum) {
  resetCursor()
  if (p.day < props.from) return navigateTo(detail(model(p)))
  focus.value = p.id
}
function step(event: KeyboardEvent) {
  if (event.target !== root.value || !points.value.length) return
  const i = points.value.findIndex((p) => p.id === focus.value)
  const last = points.value.length - 1
  const index = {
    Home: 0,
    End: last,
    ArrowRight: Math.min(last, i + 1),
    ArrowLeft: i < 0 ? last : Math.max(0, i - 1),
  }[event.key]
  if (index === undefined) return
  event.preventDefault()
  resetCursor()
  focus.value = points.value[index]!.id
}
function close() {
  resetCursor()
  focus.value = ''
}
let observer: ResizeObserver
onMounted(() => {
  // SSR uses a desktop viewBox. Size HTML overlays before deep links can focus a point.
  if (root.value?.clientWidth) {
    width.value = root.value.clientWidth
    height.value = root.value.clientHeight
  }
  observer = new ResizeObserver(([el]) => {
    if (el?.contentRect.width) {
      width.value = el.contentRect.width
      height.value = el.contentRect.height
    }
  })
  observer.observe(canvas.value!)
})
onBeforeUnmount(() => {
  resetCursor()
  observer?.disconnect()
})
</script>
<template>
  <div
    class="chart-stage"
    :class="{ docked }"
    ref="root"
    tabindex="0"
    role="group"
    aria-label="按左右方向键逐个查看节点，按 Home 或 End 跳到首尾，按 Esc 关闭"
    @keydown="step"
    @pointerleave="leave"
    @pointermove="inspect"
    @click="pin"
  >
    <svg
      ref="canvas"
      width="100%"
      height="100%"
      :viewBox="[0, 0, width, height].join(' ')"
      role="img"
      :aria-label="'模型全景图，' + points.length + ' 个观测点。切换到数据表可查看全部数值。'"
    >
      <g class="gridlines" v-memo="[grid]">
        <g v-for="t in grid.ys" :key="t.pos">
          <line :x1="left" :x2="right" :y1="t.pos" :y2="t.pos" />
          <text :x="left - (small ? 19 : 25)" :y="t.pos + 4" text-anchor="end">{{ t.label }}</text>
        </g>
        <g v-for="t in grid.xs" :key="t.pos">
          <line :x1="t.pos" :x2="t.pos" y1="36" :y2="bottom" />
          <text :x="t.pos" :y="height - 13" :text-anchor="t.pos > width - 40 ? 'end' : 'middle'">
            {{ t.label }}
          </text>
        </g>
      </g>
      <line
        v-if="x === 'date' && cut < to"
        :x1="grid.x(cut)"
        :x2="grid.x(cut)"
        y1="20"
        :y2="bottom + 9"
        stroke="var(--blue)"
        stroke-width="1"
        stroke-dasharray="5 4"
      />
      <g v-memo="[points, paths, lit, active?.id, group, small]">
        <polyline
          v-for="g in paths"
          :key="g.name"
          fill="none"
          stroke-linejoin="round"
          :points="g.path"
          :stroke="brandColor(g.name)"
          :stroke-width="lit === g.name ? 2.8 : 1.65"
          :opacity="lit ? (lit === g.name ? 1 : 0.08) : 0.64"
        />
        <circle
          v-for="p in points"
          :key="p.id"
          :data-id="p.id"
          :cx="p.x"
          :cy="p.y"
          :r="active?.id === p.id ? 7 : small ? 3.5 : 4.7"
          :fill="brandColor(p[group])"
          :opacity="lit && lit !== p[group] ? 0.22 : 0.93"
          stroke="var(--paper)"
          stroke-width="1.35"
        />
      </g>
      <line
        v-if="slice"
        :x1="slice.x"
        :x2="slice.x"
        y1="18"
        :y2="bottom + 12"
        stroke="var(--blue)"
        stroke-dasharray="4 3"
        stroke-width="1.3"
      />
      <g v-if="active" pointer-events="none" :stroke="brandColor(active[group])" fill="none">
        <path
          :d="'M' + left + ' ' + active.y + ' H' + active.x + ' V' + (bottom + 9)"
          stroke-dasharray="4 4"
          stroke-width="1"
        />
        <circle :cx="active.x" :cy="active.y" r="20" stroke-width="2" opacity=".55" />
      </g>
      <g
        v-for="{ point: p, title, dx, dy, anchor } in labels"
        :key="p.id"
        :data-id="p.id"
        :transform="'translate(' + p.x + ' ' + p.y + ')'"
        :opacity="lit && lit !== p[group] ? 0.31 : 1"
      >
        <circle
          v-if="singleBrand"
          r="7"
          fill="var(--paper)"
          :stroke="brandColor(p[group])"
          stroke-width="2"
        />
        <circle v-if="singleBrand" r="3" :fill="brandColor(p[group])" />
        <text class="point-name" v-if="title" :text-anchor="anchor" :x="dx" :y="dy + 4">
          {{ title }}
        </text>
      </g>
    </svg>
    <div
      class="node-logo"
      v-for="{ point: p } in singleBrand ? [] : labels"
      :key="p.id"
      :data-id="p.id"
      :style="{
        left: p.x + 'px',
        top: p.y + 'px',
        '--accent': brandColor(p[group]),
        opacity: lit && lit !== p[group] ? 0.36 : 1,
      }"
    >
      <Logo :model="model(p)" />
    </div>
    <div v-if="!points.length" class="plot-empty">
      {{ cut < to ? '等待下一个发布节点' : '当前范围没有可比记录' }}
    </div>
    <aside
      class="point-tip epoch-slice"
      v-if="slice"
      :class="{ floating: !pinned }"
      :style="{ left: slice.left + 'px', width: slice.width + 'px' }"
      @click.stop
      @pointermove.stop
    >
      <div class="flex justify-between">
        <b>{{ isoDay(slice.day) }}</b
        ><button v-if="pinned" @click="close" aria-label="关闭同期表现">
          <X />
        </button>
      </div>
      <p>
        自最早记录至此 · {{ slice.count }} 个{{ group === 'brand' ? '品牌' : '系列' }}的最高分{{
          slice.count > 5 ? '（前五）' : ''
        }}
      </p>
      <button v-for="p in slice.top" :key="p.id" @click="pickWinner(p)">
        <Logo :model="model(p)" /><span class="truncate"
          >{{ p.name }}{{ p.day < from ? ' ↗' : '' }}</span
        ><b>{{ value(p, y) }}</b>
      </button>
      <button
        v-if="pinned && group === 'brand' && !restricted"
        class="blue"
        @click="emit('peaks', slice.day)"
      >
        查看当日全部品牌峰值 →
      </button>
    </aside>
    <aside
      v-if="active"
      class="point-tip"
      :aria-live="focus ? 'polite' : 'off'"
      :class="{ floating: !focus }"
      :style="docked ? undefined : tip"
      @click.stop
      @pointermove.stop
    >
      <div class="flex items-center gap-2">
        <Logo :model="model(active)" /><strong>{{ active.name }}</strong
        ><button class="ml-auto" v-if="focus" @click="close" aria-label="关闭详情"><X /></button>
      </div>
      <div class="tip-meta">
        {{ active.brand }} · {{ active.date }}
        {{ y === 'domain' ? model(active).event : ' · Epoch 日期' }}
      </div>
      <div class="tip-score">
        <span>{{ y === 'domain' ? '发布领域' : indicators[y as Indicator][0] }}</span
        ><b>{{ value(active, y) }}</b>
      </div>
      <div class="tip-score" v-if="x !== 'date'">
        <span>{{ indicators[x as Indicator][0] }}</span
        ><b>{{ value(active, x) }}</b>
      </div>
      <p v-if="y === 'domain'">{{ model(active).description }}</p>
      <p v-if="y === 'eci' && active.entry?.ci">估计区间 {{ active.entry.ci.join(' – ') }}</p>
      <p v-if="y !== 'eci' && y !== 'domain'">
        受测版本 {{ active.entry?.runs[y as Indicator]?.version }}
      </p>
      <p v-if="delta" class="truncate" :title="previous?.name">
        较图中上一款 {{ previous?.name }} {{ delta }}
      </p>
      <template v-if="focus">
        <label class="nearby" v-if="nearby.length > 1">
          附近 {{ nearby.length }} 款
          <select v-model="focus" aria-label="选择附近模型">
            <option v-for="q in nearby" :value="q.id" :key="q.id">
              {{ q.name }} · {{ value(q, y) }}
            </option>
          </select>
        </label>
        <div class="point-nav">
          <span v-if="singleBrand">{{ active.series }}</span>
          <button v-else @click="emit('isolate', active.brand)">
            {{ restricted ? '品牌全系' : '只看 ' + active.brand }}
          </button>
          <button aria-label="上一款" :disabled="!previous" @click="focus = previous!.id">
            <ChevronLeft /></button
          ><span>{{ at + 1 }} / {{ siblings.length }}</span>
          <button
            aria-label="下一款"
            :disabled="!siblings[at + 1]"
            @click="focus = siblings[at + 1]!.id"
          >
            <ChevronRight />
          </button>
        </div>
        <div class="point-actions">
          <NuxtLink :to="detail(model(active))">模型详情 <ArrowUpRight /></NuxtLink>
          <button
            @click="compare(active.id)"
            :disabled="selection.length >= 4 && !selection.includes(active.id)"
          >
            <Check v-if="selection.includes(active.id)" /><Plus v-else />{{
              selection.includes(active.id)
                ? '已选对比'
                : selection.length >= 4
                  ? '对比已满'
                  : '加入对比'
            }}
          </button>
        </div>
      </template>
      <p v-else class="blue mt-2">点击定位，查看同{{ group === 'brand' ? '品牌' : '系列' }}演进</p>
    </aside>
  </div>
</template>

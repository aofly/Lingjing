<script setup lang="ts">
import { Pause, Play, Minus, Plus, X, ArrowUpRight, Globe2 } from 'lucide-vue-next'
type Layer = 'models' | 'centers' | 'clusters' | 'trade'
type Site = [string, string, string, number, number?, number?]
const highlight = ref('')
const mapped = computed(() =>
  layer.value === 'clusters' ? related.value.filter((s) => s[4] != null && s[5] != null) : [],
)
const props = defineProps<{ year?: number; initial?: Layer }>()
const layer = ref<Layer>(props.initial || 'models')
const layers = { models: '模型', centers: '数据中心', clusters: 'GPU 集群', trade: '芯片进口' }
const { data: assets, error: atlasError } = await useLazyFetch<Record<string, Site[]>>(
  '/atlas.json',
  { server: false, deep: false },
)
const sites = computed(() => {
  const result: Record<string, Site[]> = {}
  for (const site of assets.value?.[layer.value] || []) {
    if (geo[site[0]] && (layer.value !== 'trade' || site[3] > 0))
      (result[site[0]] ??= []).push(site)
  }
  return result
})
const total = (c: string) =>
  layer.value === 'models'
    ? places.value[c]?.length || 0
    : layer.value === 'trade'
      ? sites.value[c]?.[0]?.[3] || 0
      : sites.value[c]?.length || 0
const display = (c: string) => (layer.value === 'trade' ? compact(total(c)) : num(total(c)))
const unit = computed(
  () => ({ models: '款模型', centers: '座设施', clusters: '个集群', trade: ' H100e' })[layer.value],
)
const related = computed(() => [...(sites.value[selected.value] || [])].sort((a, b) => b[3] - a[3]))
const destination = computed(() => ({
  path: layer.value === 'trade' ? '/hardware' : '/compute',
  query: { metric: layer.value, q: selected.value },
}))

const loaded = ref(false)
const canvas = ref<HTMLCanvasElement>()
const paused = ref(false),
  selected = ref(''),
  hover = ref(''),
  zoom = ref(1)
const { dark } = useLibrary()
const places = computed(() => {
  const map: Record<string, Model[]> = {}
  for (const m of models) {
    if (props.year && (!m.date || Number(m.date.slice(0, 4)) > props.year)) continue
    for (const c of new Set(splitList(m.country))) if (geo[c]) (map[c] ??= []).push(m)
  }
  return map
})
const keys = computed(() =>
  layer.value === 'models'
    ? countries.filter((c) => places.value[c])
    : Object.keys(sites.value).sort((a, b) => total(b) - total(a)),
)
const cohort = computed(() => places.value[selected.value] || [])
const firms = computed(() => frequency(cohort.value.flatMap((m) => splitList(m.org))))
const frontier = computed(() => cohort.value.find((m) => m.frontier))
const query = computed(() => ({
  country: selected.value,
  to: props.year ? props.year + '-12-31' : undefined,
}))
const anchors = ref<{ c: string; x: number; y: number }[]>([])
const tooltip = ref({ left: '', top: '' })
let lon = 104,
  lat = 28,
  dirty = true,
  frame = 0,
  visible = true,
  previous = 0
let mouse: { x: number; y: number; dragged: boolean } | null = null
let nodes: { x: number; y: number; c: string }[] = []
const rad = Math.PI / 180
let borders: [number, number][][] = []
const land: number[][] = []
function choose(c: string) {
  selected.value = c
  highlight.value = ''
  hover.value = ''
  if (c && geo[c]) {
    lon = geo[c][1] + 38
    lat = geo[c][2]
    paused.value = true
  }
  dirty = true
}
function change(delta: number) {
  zoom.value = Math.min(2, Math.max(0.75, zoom.value + delta))
}
function locate(e: PointerEvent) {
  const b = canvas.value!.getBoundingClientRect(),
    x = e.clientX - b.left,
    y = e.clientY - b.top
  let dist = 15,
    hit = ''
  for (const n of nodes) {
    const d = Math.hypot(n.x - x, n.y - y)
    if (d < dist) {
      dist = d
      hit = n.c
    }
  }
  tooltip.value = {
    left: Math.max(65, Math.min(x, b.width - 65)) + 'px',
    top: Math.max(45, y) + 'px',
  }
  return hit
}
function down(e: PointerEvent) {
  canvas.value!.setPointerCapture(e.pointerId)
  mouse = { x: e.clientX, y: e.clientY, dragged: false }
}
function move(e: PointerEvent) {
  if (!mouse) {
    hover.value = locate(e)
    return
  }
  const dx = e.clientX - mouse.x,
    dy = e.clientY - mouse.y
  if (!mouse.dragged && Math.hypot(dx, dy) < 3) return
  mouse = { x: e.clientX, y: e.clientY, dragged: true }
  paused.value = true
  hover.value = ''
  selected.value = ''
  lon -= (dx * 0.34) / zoom.value
  lat = Math.max(-80, Math.min(80, lat + (dy * 0.34) / zoom.value))
  dirty = true
}
function up(e: PointerEvent) {
  if (mouse && !mouse.dragged) choose(locate(e))
  mouse = null
}
function draw() {
  const el = canvas.value!,
    ctx = el.getContext('2d')!,
    w = el.clientWidth,
    h = el.clientHeight
  if (!w || !h) return
  const dpr = Math.min(devicePixelRatio, 2)
  if (el.width !== Math.round(w * dpr) || el.height !== Math.round(h * dpr)) {
    el.width = Math.round(w * dpr)
    el.height = Math.round(h * dpr)
  }
  ctx.setTransform(dpr, 0, 0, dpr, (w * dpr) / 2, (h * dpr) / 2)
  ctx.clearRect(-w / 2, -h / 2, w, h)
  const R = Math.min(w * 0.39, h * 0.421) * zoom.value
  const a = Math.sin(lat * rad),
    b = Math.cos(lat * rad),
    c = Math.sin(lon * rad),
    d = Math.cos(lon * rad)
  function pos(x: number, y: number) {
    const k = (x - lon) * rad,
      v = y * rad,
      j = Math.cos(v) * Math.cos(k)
    return [
      Math.cos(v) * Math.sin(k) * R,
      (a * j - b * Math.sin(v)) * R,
      b * j + a * Math.sin(v),
    ] as const
  }
  function dot(x: number, y: number, r: number, color: string | CanvasGradient) {
    ctx.beginPath()
    ctx.arc(x, y, r, 0, Math.PI * 2)
    ctx.fillStyle = color
    ctx.fill()
  }
  const night = dark.value
  const shine = ctx.createRadialGradient(-R * 0.32, -R * 0.5, 0, 0, 0, R)
  ;(night
    ? ['#253f7b', '#142f68', '#152a60', '#446dc2']
    : ['#ffffff', '#eef7ff', '#c5dcff', '#92b7ff']
  ).forEach((color, i) => shine.addColorStop([0, 0.57, 0.91, 1][i]!, color))
  ctx.shadowColor = '#437cff65'
  ctx.shadowBlur = 36
  dot(0, 0, R, shine)
  ctx.shadowBlur = 0
  ctx.save()
  ctx.clip()
  ctx.lineWidth = 0.6
  ctx.strokeStyle = night ? '#a7d8ff36' : '#5081e936'
  for (let i = -180; i < 180; i += 15) {
    for (const parallel of [true, false]) {
      if (parallel && Math.abs(i) >= 90) continue
      ctx.beginPath()
      let pen = false
      for (let j = -180; j <= 180; j += 3) {
        if (!parallel && Math.abs(j) > 90) continue
        const [x, y, z] = parallel ? pos(j, i) : pos(i, j)
        if (z > 0) {
          if (pen) ctx.lineTo(x, y)
          else ctx.moveTo(x, y)
        }
        pen = z > 0
      }
      ctx.stroke()
    }
  }
  const ink = ctx.createLinearGradient(-R, -R * 0.6, R, R)
  ink.addColorStop(0, night ? '#67cfff' : '#68b9ff')
  ink.addColorStop(0.55, night ? '#6394ff' : '#4079f9')
  ink.addColorStop(1, night ? '#a88aff' : '#7754f6')
  ctx.fillStyle = ink
  ctx.beginPath()
  for (const v of land) {
    const q = v[0]! * c + v[1]! * d,
      z = q * b + v[2]! * a
    if (z < 0) continue
    const x = (v[0]! * d - v[1]! * c) * R,
      y = (a * q - b * v[2]!) * R
    const radius = R * (0.0036 + 0.0032 * z)
    ctx.moveTo(x + radius, y)
    ctx.arc(x, y, radius, 0, Math.PI * 2)
  }
  ctx.fill()
  ctx.strokeStyle = night ? '#c2e7ff78' : '#234fb880'
  ctx.lineWidth = 0.74
  ctx.beginPath()
  for (const line of borders) {
    let pen = false
    for (const [lng, latitude] of line) {
      const [x, y, z] = pos(lng, latitude)
      if (z > 0) {
        if (pen) ctx.lineTo(x, y)
        else ctx.moveTo(x, y)
      }
      pen = z > 0
    }
  }
  ctx.stroke()
  ctx.restore()
  nodes = []
  const tags: typeof anchors.value = []
  for (const country of keys.value) {
    const g = geo[country]!,
      [x, y, z] = pos(g[1], g[2])
    if (z < 0.08) continue
    const n = total(country),
      r = 2 + Math.log10(n) * 1.2
    nodes.push({ x: x + w / 2, y: y + h / 2, c: country })
    const color =
      selected.value === country
        ? '#fa734b'
        : { models: '#183fc9', centers: '#008568', clusters: '#ad5110', trade: '#7141b9' }[
            layer.value
          ]
    dot(x, y, r * 2.45, color + '30')
    dot(x, y, r + 1.35, 'white')
    dot(x, y, r, color)
    if (
      !selected.value &&
      z > 0.36 &&
      n >= (layer.value === 'models' ? 32 : 1) &&
      tags.length < 3
    ) {
      const tx = x + (x > 0 ? 1 : -1) * 65,
        ty = y - 24
      if (
        Math.abs(tx) < w / 2 - 54 &&
        Math.abs(ty) < h / 2 - 58 &&
        tags.every((t) => Math.abs(t.x - tx) > 115 || Math.abs(t.y - ty) > 45)
      ) {
        ctx.strokeStyle = '#4979ea'
        ctx.lineWidth = 1
        ctx.beginPath()
        ctx.moveTo(x, y)
        ctx.lineTo(tx, ty)
        ctx.stroke()
        tags.push({ c: country, x: tx, y: ty })
      }
    }
  }
  if (mapped.value.length) {
    for (const site of mapped.value) {
      const [x, y, z] = pos(site[4]!, site[5]!)
      if (z <= 0) continue
      const focused = highlight.value === site[1]
      dot(x, y, focused ? 6 : 2.6, 'white')
      dot(x, y, focused ? 4.5 : 1.8, focused ? '#f34e23' : '#92391a')
    }
  }
  if (land.length) loaded.value = true
  anchors.value = tags
}
function tick(time: number) {
  frame = requestAnimationFrame(tick)
  if (!visible || time - previous < 40) return
  if (!paused.value && !mouse && !hover.value) {
    lon += Math.min(80, time - previous) * 0.002
    dirty = true
  }
  previous = time
  if (dirty) {
    draw()
    dirty = false
  }
}
watch(layer, () => {
  choose('')
  lon = layer.value === 'centers' ? -75 : 104
  lat = 28
})
watch(keys, () => {
  anchors.value = []
  nodes = []
  hover.value = ''
})
watch([dark, zoom, hover, highlight, keys], () => {
  dirty = true
  if (!total(selected.value)) selected.value = ''
})
let size: ResizeObserver, observer: IntersectionObserver
onMounted(() => {
  paused.value = matchMedia('(prefers-reduced-motion: reduce)').matches
  size = new ResizeObserver(() => {
    dirty = true
  })
  size.observe(canvas.value!)
  observer = new IntersectionObserver((entries) => {
    visible = !!entries[0]?.isIntersecting
  })
  observer.observe(canvas.value!)
  $fetch<typeof borders>('/borders.json')
    .then((lines) => {
      borders = lines
      dirty = true
    })
    .catch(() => {
      /* land mask remains usable */
    })
  const img = new Image()
  img.onload = () => {
    const mask = document.createElement('canvas')
    mask.width = img.width
    mask.height = img.height
    const ctx = mask.getContext('2d')!
    ctx.drawImage(img, 0, 0)
    const pixels = ctx.getImageData(0, 0, img.width, img.height).data
    for (let j = -80; j < 81; j++) {
      const v = j * 1.1,
        cos = Math.cos(v * rad),
        n = Math.round(324 * cos)
      for (let i = 0; i < n; i++) {
        const x = (i * 360) / n - 180
        if (pixels[4 * (Math.floor((90 - v) * 6) * img.width + Math.floor((180 + x) * 6))]! > 128)
          land.push([Math.sin(x * rad) * cos, Math.cos(x * rad) * cos, Math.sin(v * rad)])
      }
    }
    dirty = true
  }
  img.onerror = () => {
    loaded.value = true
  }
  img.src = '/land.png'
  frame = requestAnimationFrame(tick)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  size?.disconnect()
  observer?.disconnect()
})
</script>
<template>
  <div class="globe">
    <div class="map-layers" v-if="!year">
      <button v-for="(label, k) in layers" :aria-pressed="layer === k" @click="layer = k">
        {{ label }}
      </button>
    </div>
    <div class="map-note" v-if="!year">
      <span v-if="layer !== 'models' && atlasError">图层加载失败</span
      ><template v-else
        >Epoch AI ·
        {{
          layer === 'models'
            ? '开发者所在地区'
            : layer === 'trade'
              ? '季度进口估算 · H100e'
              : '追踪样本 · 按所在地'
        }}
        · {{ keys.length }} 地区{{ layer === 'trade' ? '（正值）' : '' }}</template
      >
    </div>
    <div v-if="!loaded" class="globe-loading" aria-label="正在加载地球"></div>
    <canvas
      ref="canvas"
      aria-label="全球智能版图，拖动旋转，选择地区探索模型"
      :class="{ hit: hover }"
      @pointerdown="down"
      @pointermove="move"
      @pointerup="up"
      @pointercancel="mouse = null"
      @pointerleave="hover = ''"
      @wheel="
        (e) => {
          if (e.ctrlKey || e.metaKey) {
            e.preventDefault()
            change(e.deltaY < 0 ? 0.1 : -0.1)
          }
        }
      "
    />
    <template v-if="!selected">
      <button
        v-for="p in anchors.filter((t) => total(t.c))"
        :key="p.c"
        class="pin"
        :style="{ left: 'calc(50% + ' + p.x + 'px)', top: 'calc(50% + ' + p.y + 'px)' }"
        @click="choose(p.c)"
        @pointerenter="paused = true"
      >
        {{ region(p.c) }} <b>{{ display(p.c) }}</b>
      </button>
    </template>
    <span v-if="hover" class="pin hover" :style="tooltip"
      >{{ region(hover) }} · {{ display(hover) }} {{ unit }}</span
    >
    <div class="globebar">
      <button aria-label="放大地球" @click="change(0.2)"><Plus /></button>
      <button aria-label="缩小地球" @click="change(-0.2)"><Minus /></button>
      <button :aria-label="paused ? '旋转地球' : '暂停地球'" @click="paused = !paused">
        <Play v-if="paused" /><Pause v-else />
      </button>
    </div>
    <label class="worldselect"
      ><Globe2 :size="16" /><select
        aria-label="选择国家或地区"
        :value="selected"
        @change="choose(($event.target as HTMLSelectElement).value)"
      >
        <option value="">全球智能版图</option>
        <option v-for="c in keys" :value="c">{{ region(c) }} · {{ display(c) }}</option>
      </select></label
    >
    <div v-if="selected" class="place panel">
      <button class="float-right" aria-label="关闭地区" @click="choose('')"><X /></button>
      <h3>{{ region(selected) }}</h3>
      <template v-if="layer !== 'models'">
        <p>{{ display(selected) }} {{ unit }} · 仅含追踪样本</p>
        <p v-if="mapped.length">{{ mapped.length }} 项有上游参考坐标，棕点可能重叠</p>
        <NuxtLink
          class="site-link"
          v-for="site in related.slice(0, 5)"
          @mouseenter="highlight = site[1]"
          @mouseleave="highlight = ''"
          @focus="highlight = site[1]"
          @blur="highlight = ''"
          :to="{ path: destination.path, query: { metric: layer, entity: site[1] } }"
        >
          <b>{{ region(site[1]) }} ↗</b><small>{{ site[2] }} · {{ compact(site[3]) }} H100e</small>
        </NuxtLink>
        <NuxtLink class="blue" :to="destination">查看地区记录 →</NuxtLink>
      </template>
      <template v-else>
        <NuxtLink class="blue" :to="{ path: '/models', query }"
          >{{ num(cohort.length) }} 款模型 · {{ num(firms.length) }} 家参与机构 ↗</NuxtLink
        >
        <p>参与厂商与研究机构</p>
        <div class="flex flex-wrap gap-2">
          <NuxtLink
            v-for="org in firms.slice(0, 3)"
            class="chip"
            :to="{ path: '/models', query: { ...query, org } }"
            >{{ org }}</NuxtLink
          >
        </div>
        <template v-if="frontier"
          ><p>Epoch 标注的前沿模型</p>
          <NuxtLink :to="detail(frontier)">{{ frontier.name }} ↗</NuxtLink></template
        >
        <p>最近发布</p>
        <NuxtLink
          v-for="m in cohort.filter((m) => m.date).slice(0, 2)"
          class="flex items-center gap-2"
          :to="detail(m)"
          ><Logo :model="m" />{{ m.name }}<ArrowUpRight :size="14"
        /></NuxtLink>
        <NuxtLink class="blue" :to="{ path: '/rankings', query, hash: '#evolution' }"
          >观察能力演进 →</NuxtLink
        ></template
      >
    </div>
  </div>
</template>

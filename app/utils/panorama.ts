import { epochById, epochData, reading, type Entry, type Indicator } from './epoch'
import { profiles, domains } from './catalog'

export const oneDay = 86400000
export const dayOf = (date: string) => Date.parse(date) / oneDay
export const isoDay = (day: number) => new Date(day * oneDay).toISOString().slice(0, 10)
export const colors: Record<string, string> = {
  OpenAI: '#10a487',
  Anthropic: '#e37449',
  Google: '#3676f4',
  DeepSeek: '#1261ec',
  Qwen: '#8861eb',
  Meta: '#09a6c9',
  Kimi: '#414a70',
  'Z.ai': '#ca5490',
  xAI: '#647187',
  'Mistral AI': '#ee992b',
  'Claude Opus': '#e37449',
  'Claude Sonnet': '#855dd3',
  'Claude Fable': '#209c86',
  'Claude Haiku': '#3174dc',
  Claude: '#808ba5',
  GPT: '#10a487',
  'OpenAI o': '#0070bc',
  'gpt-oss': '#a98236',
  'DeepSeek V': '#1261ec',
  'DeepSeek R': '#00a5b8',
  Gemini: '#3676f4',
  Gemma: '#dd5099',
  Llama: '#2183ee',
  Muse: '#11ad9c',
  Tencent: '#23a8a4',
  MiniMax: '#e95872',
  Amazon: '#cf8721',
}
export const popular = Object.keys(colors).slice(0, 10)
export const brandColor = (s: string) =>
  colors[s] ||
  'hsl(' + Array.from(s).reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 360, 0) + ' 52% 51%)'
export type Axis = Indicator | 'date' | 'domain'
export type Dot = Pick<Entry, 'name' | 'date' | 'brand' | 'series' | 'id' | 'open' | 'icon'> & {
  day: number
  entry?: Entry
  domain: string
}
export const cohort: Dot[] = epochData.map((e) => ({
  ...e,
  day: dayOf(e.date),
  entry: e,
  domain: 'text',
}))
const names: Record<string, string> = {
  openai: 'OpenAI',
  anthropic: 'Anthropic',
  google: 'Google',
  deepmind: 'Google',
  qwen: 'Qwen',
  moonshotai: 'Kimi',
  'x-ai': 'xAI',
  mistralai: 'Mistral AI',
  meta: 'Meta',
}
export const officialDots: Dot[] = profiles
  .filter((m) => m.released)
  .map((m) => {
    const linked = epochById.get(m.id)
    const prefix = m.id.split('/')[0]!
    return {
      id: m.id,
      name: m.name,
      date: m.released!,
      day: dayOf(m.released!),
      domain: m.domain,
      brand: linked?.brand || names[prefix] || m.provider,
      series: m.family!,
      open: m.open,
      icon: null,
    }
  })
export const categories = Object.keys(domains).reverse()
export const axisValue = (d: Dot, k: Axis) =>
  k === 'date' ? d.day : k === 'domain' ? categories.indexOf(d.domain) : reading(d.entry, k)
export type Datum = Dot & { vx: number; vy: number }
export function project(
  data: Dot[],
  x: Axis,
  y: Axis,
  records: boolean,
  group: 'series' | 'brand',
) {
  const points: Datum[] = []
  for (const d of data) {
    const vx = axisValue(d, x),
      vy = axisValue(d, y)
    if (vx !== undefined && vy !== undefined) points.push({ ...d, vx, vy })
  }
  points.sort((a, b) => a.day - b.day || b.vy - a.vy || (a.id < b.id ? -1 : 1))
  if (!records || y === 'domain') return points
  const best = new Map<string, number>()
  return points.filter((p) => {
    const name = p[group]
    if (p.vy <= (best.get(name) ?? -Infinity)) return false
    best.set(name, p.vy)
    return true
  })
}
export function scale(values: number[], key: Axis, steps: number) {
  if (key === 'domain')
    return { min: -0.5, max: categories.length - 0.5, ticks: categories.map((_, i) => i) }
  const lo = values.length ? Math.min(...values) : 0,
    hi = values.length ? Math.max(...values) : 100
  const delta = Math.max(hi - lo, Math.min(10, Math.abs(hi) || 1))
  const step =
    [0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 100].find((n) => n >= delta / steps) ?? 100
  const min = Math.max(0, Math.floor((lo - (lo === hi ? delta / 2 : 0)) / step) * step)
  const max = Math.min(
    key === 'eci' ? Infinity : 100,
    Math.ceil((hi + (lo === hi ? delta / 2 : 0)) / step) * step,
  )
  const ticks: number[] = []
  for (let v = min; v <= max + 0.001; v += step) ticks.push(+v.toFixed(2))
  return { min, max, ticks }
}
export function calendar(lo: number, hi: number, steps: number) {
  const ticks: number[] = []
  const first = new Date(lo * oneDay),
    span = hi - lo
  if (span < 90) {
    const step = Math.max(1, Math.ceil(span / steps))
    for (let n = lo; n <= hi; n += step) ticks.push(n)
  } else {
    const step = [1, 2, 3, 4, 6, 12, 24, 36, 60].find((n) => n * 31 * steps >= span) ?? 120
    const month = first.getUTCFullYear() * 12 + first.getUTCMonth()
    for (let n = month - (month % step); n <= month + span / 28 + 2; n += step) {
      const day = Date.UTC(Math.floor(n / 12), n % 12, 1) / oneDay
      if (day >= lo && day <= hi) ticks.push(day)
    }
  }
  if (ticks.length < 2 && hi > lo) return { min: lo, max: hi, ticks: [lo, hi] }
  return { min: lo, max: hi, ticks }
}
export type Point = Datum & { x: number; y: number }
type Box = { x: number; y: number; w: number; h: number }
type Label = { point: Point; title: string; dx: number; dy: number; anchor: string }
// Only annotations move. The underlying observation stays at its precise coordinate.
export function placeLabels(
  points: Point[],
  width: number,
  height: number,
  left: number,
  small: boolean,
  focus: string,
  group: 'brand' | 'series',
) {
  const occupied: Box[] = [],
    labels: Label[] = []
  const space = (a: Box, b: Box) =>
    Math.max(Math.abs(a.x - b.x) - (a.w + b.w) / 2, Math.abs(a.y - b.y) - (a.h + b.h) / 2)
  const fits = (a: Box) =>
    a.x - a.w / 2 >= left - 16 &&
    a.x + a.w / 2 < width - 3 &&
    a.y - a.h / 2 >= 0 &&
    a.y + a.h / 2 < height &&
    occupied.every((b) => space(a, b) > 2)
  const byScore = points.slice().sort((a, b) => b.vy - a.vy || b.day - a.day)
  const top = new Set<string>(),
    preferred = new Set<string>()
  for (const p of byScore)
    if (!top.has(p[group])) {
      top.add(p[group])
      preferred.add(p.id)
    }
  const leaders = new Set<string>()
  let high = -Infinity
  for (const p of points)
    if (p.vy > high) {
      leaders.add(p.id)
      high = p.vy
    }
  const limit = Math.min(
    points.length,
    small ? 7 : Math.round(width / (group === 'series' ? 98 : 75)),
  )
  const distances = new Map<Point, number>()
  const radius = small ? 12 : 16
  for (let i = 0; i < limit; i++) {
    // Farthest point sampling keeps time periods and brands represented.
    let best = -Infinity,
      next: Point | undefined
    for (const p of byScore) {
      const box = { x: p.x, y: p.y, w: radius * 2, h: radius * 2 }
      if (!fits(box)) continue
      // Cache the nearest annotation distance across sampling passes.
      const distance = distances.get(p) ?? 260
      const fresh = !labels.some((l) => l.point[group] === p[group])
      const score =
        (p.id === focus ? 5000 : 0) +
        (preferred.has(p.id) ? 27 : 0) +
        (fresh ? 25 : 0) +
        (popular.includes(p.brand) ? 36 : 0) +
        (leaders.has(p.id) ? 24 : 0) +
        distance
      if (score > best) {
        best = score
        next = p
      }
    }
    if (!next || (i > 2 && best < (small ? 95 : 108))) break
    const p = next
    for (const q of byScore) {
      distances.set(q, Math.min(distances.get(q) ?? 260, Math.hypot(q.x - p.x, (q.y - p.y) * 1.45)))
    }
    occupied.push({ x: p.x, y: p.y, w: radius * 2, h: radius * 2 })
    const title = p.name.replace(/ \(([A-Z][a-z]+) (20\d\d)\)$/, ' · $1 $2')
    const w =
      Array.from(title).reduce(
        (n, c) =>
          n + (/[il. 1-]/.test(c) ? 4 : /[MW]/.test(c) ? 11 : /[^\x00-\x7f]/.test(c) ? 14 : 7.6),
        4,
      ) * (small ? 0.87 : 1)
    const r = radius + 5
    const choices = [
      [0, -r - 7],
      [0, r + 7],
      [r + w / 2, 0],
      [-r - w / 2, 0],
      [-w / 2 + 10, -r - 7],
      [-w / 2 + 10, r + 7],
      [w / 2 - 10, -r - 7],
      [w / 2 - 10, r + 7],
    ] as const
    let cost = Infinity,
      dx = 0,
      dy = 0
    for (const [x, y] of choices) {
      const a = { x: p.x + x, y: p.y + y, w, h: small ? 15 : 18 }
      if (!fits(a)) continue
      let penalty = 0
      for (const q of points) {
        if (Math.abs(a.x - q.x) < a.w / 2 + 8 && Math.abs(a.y - q.y) < a.h / 2 + 8) penalty++
        if (penalty >= cost) break
      }
      if (penalty < cost) {
        cost = penalty
        dx = x
        dy = y
        if (!cost) break
      }
    }
    if (cost < Infinity) occupied.push({ x: p.x + dx, y: p.y + dy, w, h: small ? 15 : 18 })
    labels.push({ point: p, title: cost < Infinity ? title : '', dx, dy, anchor: 'middle' })
  }
  return labels
}

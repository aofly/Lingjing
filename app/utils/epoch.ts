import snapshot from '../../data/export/epoch.json'

export const indicators = {
  eci: ['综合能力 · ECI', 'Epoch 综合能力指数，分数越高，跨任务表现整体越好。'],
  gpqa: ['科学推理', 'GPQA Diamond · 研究生难度的物理、化学和生物学问题'],
  otis: ['竞赛数学', 'OTIS Mock AIME 2024–2025 · 数学竞赛模拟题'],
  facts: ['事实问答', 'SimpleQA Verified · 有明确答案的简短事实问题'],
  code: ['软件工程', 'MirrorCode · 无原始源码时端到端重写完整程序'],
  math: ['前沿数学 1–3', 'FrontierMath v2 · 第 1–3 级私有题集'],
  tier4: ['前沿数学 4', 'FrontierMath v2 · 第 4 级私有题集'],
  chess: ['国际象棋', 'Chess Puzzles · 求解国际象棋战术题'],
} as const
export type Indicator = keyof typeof indicators
export const indicatorKeys = Object.keys(indicators) as Indicator[]
export type Run = { mean: number; version: string; started: string | null; id: string }
export type Entry = {
  id: string
  name: string
  org: string
  date: string
  brand: string
  series: string
  icon: string | null
  open: boolean | null
  eci: number
  ci: number[] | null
  runs: Partial<Record<Indicator, Run>>
}
export const epochData: Entry[] = snapshot.models
export const epochById = new Map(epochData.map((e) => [e.id, e]))
export const epochDay = snapshot.asOf
export const epochSource = snapshot.source
export function reading(e: Entry | undefined, key: Indicator) {
  if (!e) return
  if (key === 'eci') return e.eci
  const run = e.runs[key]
  if (run) return run.mean * 100
}
export function metricText(e: Entry | undefined, key: Indicator) {
  const value = reading(e, key)
  if (value === undefined) return '—'
  return value.toFixed(2) + (key === 'eci' ? '' : '%')
}
export const inPanorama = (id: string, key: Indicator = 'eci', onlyOpen = false) => ({
  path: '/',
  query: { focus: id, y: key, only: onlyOpen ? 'open' : undefined },
  hash: '#panorama',
})

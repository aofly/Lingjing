import catalog from '../../generated/index.json'
import metadata from '../../generated/manifest.json'
export type Model = {
  id: string
  name: string
  org: string
  brand: string
  country: string
  domain: string
  weight: string
  date: string
  frontier: boolean
}
export type Board = 'eci' | 'aa' | 'arena'
export type Source = Board | 'models' | 'usage'
export type Snapshot = {
  revision: string
  synced: string
  version: string
  span: string[]
  upstream?: string
}
export type Status = Partial<Snapshot> & {
  checked: string
  status: string
  count: number
  span: string[]
  history: Snapshot[]
  linked: number
  message?: string
  captured?: string
  runs?: number
  runSpan?: string[]
}
export type Score = {
  name: string
  uid?: string
  model?: string
  brand: string
  org: string
  date: string
  weight?: string
  ci?: number[]
  scores: Record<string, number>
  ranks?: Record<string, number>
  runs: Record<string, { version: string; started: string; id: string }>
}
export type Traffic = {
  name: string
  model?: string
  org: string
  brand: string
  period: string
  date: string
  tokens: number
  rank: number | null
  change: string
}
type Packed = [string, string, number, number, string, number, number, number, boolean]
const pool = catalog.pool
export const models: Model[] = (catalog.rows as Packed[]).map(
  ([id, name, org, brand, date, domain, country, weight, frontier]) => ({
    id,
    name,
    org: pool[org]!,
    brand: pool[brand]!,
    date,
    domain: pool[domain]!,
    country: pool[country]!,
    weight: pool[weight]!,
    frontier,
  }),
)
export const byId = new Map(models.map((m) => [m.id, m]))
export const manifest = metadata as unknown as Record<Source, Status>
export const boards: Board[] = ['eci', 'aa', 'arena']
export const sources: Source[] = ['models', ...boards, 'usage']
export const credits = {
  models: [
    'Epoch AI · AI Models',
    'https://epoch.ai/data/ai-models',
    'CC BY 4.0',
    '模型按原表收录。发布日期或论文发表日取 Publication date，多机构合作按各地区分别计入，全球总量按记录统计。',
  ],
  eci: [
    'Epoch AI · ECI',
    'https://epoch.ai/eci',
    'CC BY 4.0',
    'ECI 是 Epoch 的能力估计，会随着新增评测重新拟合。单项仅展示可唯一匹配的原始均分，保留版本和运行时间。',
  ],
  aa: [
    'Artificial Analysis',
    'https://artificialanalysis.ai/data-api',
    '受 Data Platform Terms 约束',
    '免费接口仅限内部使用。公开展示需要相应再分发权。综合指数与各项评测分别显示，保留推理模式。',
  ],
  arena: [
    'Arena',
    'https://arena.ai/leaderboard/chat/text',
    '受 Arena 使用条款约束',
    '用户盲测偏好评分。各榜单口径独立，网站条款限制自动采集，需获授权的榜单导出。',
  ],
  usage: [
    'OpenRouter',
    'https://openrouter.ai/rankings',
    'CC BY 4.0',
    '仅代表 OpenRouter 公开流量。Token 指输入与输出的计量单位，各厂商分词器不同，不代表请求数、用户数或全球份额。',
  ],
} as const
export const metrics = [
  '参数量',
  '训练算力 · FLOP',
  '训练数据规模',
  '训练计算成本 · 2023 USD',
  '训练时长 · 小时',
  '激活参数量',
]
export const labels: Record<string, string> = {
  Language: '语言',
  Vision: '视觉',
  Multimodal: '多模态',
  Biology: '生物学',
  Video: '视频',
  'Image generation': '图像生成',
  Speech: '语音',
  Audio: '音频',
  Robotics: '机器人',
  Games: '游戏',
  Medicine: '医学',
  Recommendation: '推荐',
  Other: '其他',
  '3D modeling': '三维建模',
  Mathematics: '数学',
  'Materials science': '材料科学',
  'Earth science': '地球科学',
  Driving: '驾驶',
  Cybersecurity: '网络安全',
  Search: '搜索',
  Psychology: '心理学',
  Astronomy: '天文学',
}
export const splitList = (s: string) =>
  s
    ? s
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean)
    : []
export const distinct = (a: string[]) => [...new Set(a.filter(Boolean))]
export function frequency(list: string[]) {
  const map = new Map<string, number>()
  for (const s of list) if (s) map.set(s, (map.get(s) || 0) + 1)
  return [...map.keys()].sort((a, b) => map.get(b)! - map.get(a)!)
}
export const countries = frequency(models.flatMap((m) => splitList(m.country)))
export const organizations = frequency(models.flatMap((m) => splitList(m.org)))
export const categories = frequency(models.flatMap((m) => splitList(m.domain)))
export const detail = (m: Model) => '/model/' + m.id
export const weightName = (w?: string) =>
  w === 'Yes' ? '开放权重' : w === 'No' ? '未开放权重' : '未披露'
export const match = (m: Model, q: string) =>
  [
    m.name,
    m.brand,
    m.org,
    m.domain,
    m.country,
    ...splitList(m.domain).map((d) => labels[d]),
    ...splitList(m.country).map(region),
  ]
    .join(' ')
    .toLowerCase()
    .includes(q.trim().toLowerCase())
export const num = (n: number) => n.toLocaleString('en-US')
export function compact(n: number) {
  if (!Number.isFinite(n)) return '—'
  if (Math.abs(n) >= 1e15 || (n && Math.abs(n) < 0.001)) return n.toExponential(2)
  return new Intl.NumberFormat('en-US', {
    notation: 'compact',
    maximumSignificantDigits: 3,
  }).format(n)
}
export const scoreText = (n?: number) => (n == null ? '—' : String(+n.toFixed(4)))
export const displayTime = (s?: string | null) =>
  !s
    ? '未提供'
    : s.length === 10
      ? s
      : !Number.isFinite(Date.parse(s))
        ? s
        : new Date(Date.parse(s) + 28800000).toISOString().slice(0, 16).replace('T', ' ')
export const palette = [
  '#316af4',
  '#8856df',
  '#00a98f',
  '#e07748',
  '#427db3',
  '#d45487',
  '#66709e',
  '#bd8f16',
  '#088dbc',
  '#5960de',
]
const hues: Record<string, string> = {
  OpenAI: '#12a58c',
  Anthropic: '#df7951',
  Google: '#4285ee',
  DeepSeek: '#3459e6',
  Meta: '#1777ea',
  Alibaba: '#8663ed',
  xAI: '#677293',
  'Z.ai': '#5061aa',
  Moonshot: '#169ccb',
  MiniMax: '#d95490',
  'Mistral AI': '#ee962e',
}
export const hue = (s: string) =>
  hues[s] || palette[Array.from(s).reduce((a, c) => a + c.charCodeAt(0), 0) % palette.length]!
export const periodName: Record<string, string> = {
  day: '24 小时',
  week: '7 天',
  month: '30 天',
  daily: '日榜',
}
export const pointId = (r: Score) => r.uid || r.name
export const metricTitle = (s: string) =>
  s === 'artificial_analysis_intelligence_index' ? 'Intelligence Index' : s?.replaceAll('_', ' ')
export const profileFields: Record<string, string> = {
  Task: '任务',
  Approach: '架构与方法',
  'Base model': '基础模型',
  Parameters: '参数量',
  'Active parameters': '激活参数量',
  'Training compute (FLOP)': '训练算力 · FLOP',
  'Training dataset size (total)': '训练数据规模',
  'Training hardware': '训练硬件',
  'Hardware quantity': '硬件数量',
  'Training chip-hours': '训练芯片小时',
  'Training time (hours)': '训练时长 · 小时',
  'Training compute cost (2023 USD)': '训练计算成本 · 2023 USD',
  'Numerical format': '数值格式',
  'Training power draw (W)': '训练功率 · W',
  'Training cloud compute vendor': '云服务商',
  'Model accessibility': '访问方式',
  'Training code accessibility': '训练代码',
  Confidence: '置信度',
  'Parameters notes': '参数说明',
  'Dataset size notes': '数据规模说明',
  'Training compute notes': '训练算力说明',
  Reference: '参考文献',
  Authors: '作者',
  Abstract: '摘要',
  'Last modified': '记录修改时间',
}
export type Profile = Record<string, string>
export async function getProfile(id: string) {
  const path = '/profiles/' + id.slice(0, 2) + '.json'
  if (import.meta.server) {
    const { readFile } = await import('node:fs/promises')
    return (
      JSON.parse(await readFile('generated/public' + path, 'utf8')) as Record<string, Profile>
    )[id]!
  }
  const shard = await $fetch<Record<string, Profile>>(path)
  return shard[id]!
}

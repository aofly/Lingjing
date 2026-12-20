import snapshot from '../../data/export/models.json'

export type Model = (typeof snapshot.models)[number]
export const models: Model[] = snapshot.models
export const updated = snapshot.platform.date
export const source = snapshot.platform.source
export const providers = [...new Set(models.map((m) => m.provider))].sort((a, b) =>
  a.localeCompare(b, 'en'),
)
export const byId = new Map(models.map((m) => [m.id, m]))
export const detail = (m: Model) => '/model/' + m.id.replace('/', '--')
export const metrics = {
  score: '智能指数',
  coding: '编程智能体',
  languages: '多语言',
  engineering: '工程',
  finance: '财会',
  legal: '法律',
}
export type Metric = keyof typeof metrics
export const modeNames: Record<string, string> = {
  text: '文本',
  representation: '文本向量',
  image: '图像',
  audio: '音频',
  video: '视频',
  file: '文件',
  weather: '气象场',
  sequence: '序列',
  molecule: '分子',
  structure: '三维结构',
  signal: '调控信号',
}
export const modes = (list: string[]) => list.map((i) => modeNames[i]).join('、') || '—'
export const media = (m: Model) => m.outputs.find((x) => x !== 'text') || 'text'
export const contextSize = (v: number | null) =>
  !v
    ? '—'
    : v >= 1000000
      ? +(v / 1000000).toFixed(2) + 'M'
      : v >= 1000
        ? Math.round(v / 1000) + 'K'
        : String(v)
export const money = (v: number | null) => (v === null ? '—' : '$' + Number(v.toPrecision(4)))
export const features = (m: Model) =>
  [
    m.reasoning ? '深度推理' : '',
    m.tools ? '工具调用' : '',
    m.structured ? '结构化输出' : '',
  ].filter(Boolean)
export function summary(m: Model) {
  if (m.description) return m.description
  const e = epochById.get(m.id)
  if (e && !m.route)
    return (
      m.name +
      ' 属于 ' +
      e.series +
      ' 系列。Epoch AI 记录的模型日期为 ' +
      e.date +
      '，综合能力指数为 ' +
      e.eci +
      '。'
    )
  const f = features(m)
  return (
    m.provider +
    ' 的' +
    (m.open ? '开放权重' : '') +
    modeNames[media(m)] +
    '生成模型，支持' +
    modes(m.inputs) +
    '输入，' +
    modes(m.outputs) +
    '输出。' +
    (f.length ? '支持' + f.join('、') + '。' : '')
  )
}
const searchIndex = new Map<string, string>()
export function match(m: Model, q: string) {
  const clean = (s: string) => s.toLowerCase().replace(/[\s._\-/]/g, '')
  if (!q) return true
  if (!searchIndex.has(m.id)) {
    const e = epochById.get(m.id)
    searchIndex.set(
      m.id,
      clean(
        [
          m.name,
          m.provider,
          m.brand,
          m.family,
          m.series,
          m.id,
          e?.name,
          e?.org,
          ...m.tags,
          summary(m),
        ].join(' '),
      ),
    )
  }
  return searchIndex.get(m.id)!.includes(clean(q))
}
export const profiles = models.filter((m) => m.official)
export const historyOf = (family: string) =>
  profiles.filter((m) => m.family === family && m.released).reverse()
export const domains: Record<string, string> = {
  text: '通用智能',
  image: '图像生成',
  video: '视频生成',
  audio: '语音音乐',
  science: '科学计算',
}
export const sections: Record<string, string[]> = {
  text: [
    'openai/gpt-6.3-astra',
    'anthropic/claude-fable-5.2',
    'google/gemini-4-neon',
    'deepseek/deepseek-v4.1-flash-1214',
    'moonshotai/kimi-k3.1-pro',
    'qwen/qwen4-max',
  ],
  image: [
    'google/gemini-nano-banana-3',
    'openai/images-2.6',
    'bfl/flux-2-pro',
    'stability/stable-diffusion',
    'qwen/qwen-image-2.1-pro',
    'openai/gpt-image-1.5',
  ],
  video: [
    'google/gemini-omni-1.2-flash',
    'openai/sora-2',
    'alibaba/wan-3.0-video',
    'google/veo-3.1-preview',
    'google/veo-3',
    'openai/sora-turbo',
  ],
  audio: [
    'google/lyria-4',
    'openai/gpt-4o-mini-tts',
    'qwen/qwen3-asr-flash',
    'openai/whisper',
    'google/lyria-3-pro-preview',
  ],
  science: [
    'deepmind/alphafold-3',
    'deepmind/weathernext-2',
    'deepmind/alphagenome',
    'deepmind/alphafold-2',
  ],
}
export function picks(domain: string) {
  return sections[domain]!.map((id) => byId.get(id)!)
}
export const recommended = [...new Set([...picks('text'), ...models])]
export function displayDate(m: Model) {
  return m.released?.replaceAll('-', '.') || '日期待核实'
}
export function weightStatus(m: Model) {
  const status = m.open === null ? '未标注' : m.open ? '开放权重' : '未开放权重'
  if (!m.weightConflict) return status
  return (
    (m.listed ? '平台' : '档案') +
    '：' +
    status +
    ' · Epoch：' +
    (m.open ? '未开放权重' : '开放权重')
  )
}

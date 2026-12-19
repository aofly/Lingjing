import snapshot from '../../data/export/models.json'

export type Model = (typeof snapshot.models)[number]
export const models: Model[] = snapshot.models
export const updated = snapshot.date
export const source = snapshot.source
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
  image: '图像',
  audio: '音频',
  video: '视频',
  file: '文件',
}
export const modes = (list: string[]) => list.map((i) => modeNames[i]).join('、')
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
  [m.reasoning ? '深度推理' : '', m.tools ? '工具调用' : '', m.structured ? '结构化输出' : ''].filter(
    Boolean,
  )
export function summary(m: Model) {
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
export function match(m: Model, q: string) {
  const clean = (s: string) => s.toLowerCase().replace(/[\s._\-/]/g, '')
  return !q || clean(m.name + ' ' + m.provider + ' ' + m.id + ' ' + summary(m)).includes(clean(q))
}
export const featured = [
  'openai/gpt-6.3-astra',
  'anthropic/claude-fable-5.2',
  'google/gemini-4-neon',
  'deepseek/deepseek-v4.1-flash-1214',
  'qwen/qwen4-max',
  'moonshotai/kimi-k3.1-pro',
  'x-ai/grok-4.7',
  'z-ai/glm-5.4',
  'minimax/minimax-m4',
  'google/gemini-nano-banana-3',
  'meta/muse-wonder',
  'mistralai/mistral-5-flash',
]
export const recommended = [...new Set([...featured.flatMap((id) => byId.get(id) ?? []), ...models])]

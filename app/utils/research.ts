import companyMetrics from '../../generated/companies.json'
import registry from '../../generated/research.json'
export const fields = {
  industry: {
    title: '产业',
    en: 'Industry',
    question: '前沿实验室如何成长？',
    subtitle: '从营收和融资到招聘，观察人工智能公司的经营规模与资源投入。',
    feeds: ['companies', 'hiring'],
  },
  compute: {
    title: '算力',
    en: 'Compute',
    question: '算力建在哪里，谁在使用？',
    subtitle: '分开观察数据中心、GPU 集群、芯片所有者与算力使用者。',
    feeds: ['centers', 'clusters', 'owners', 'users'],
  },
  hardware: {
    title: '硬件',
    en: 'Hardware',
    question: '芯片性能如何演进？',
    subtitle: '沿着加速器、出货、进口与上游零部件，追踪算力的技术基础。',
    feeds: ['chips', 'sales', 'trade', 'components'],
  },
  impact: {
    title: '应用',
    en: 'Adoption & society',
    question: '哪些研究开始使用 AI？',
    subtitle: '从论文中的使用披露、公众调查和漏洞报告，观察人工智能与社会的变化。',
    feeds: ['papers', 'math', 'poll', 'safety'],
  },
} as const
export type Area = keyof typeof fields
export type Point = [string, string, number, Record<string, string>]
export const indicators = Object.entries(registry).flatMap(([feed, meta]) =>
  meta.metrics.map((m) => ({ ...m, feed, page: meta.page, captured: meta.captured })),
)
export const areaMetrics = (area: Area) =>
  indicators.filter((m) => (fields[area].feeds as readonly string[]).includes(m.feed))
export const displayValue = (v: number, unit: string) =>
  unit === '%' ? +v.toFixed(2) + '%' : compact(v) + ' ' + unit
export const sourceUrl = (page: string) => 'https://epoch.ai/data/' + page
export function companyLink(brand: string) {
  const metric = (companyMetrics as Record<string, string>)[brand]
  return metric ? { path: '/industry', query: { entity: brand, metric } } : undefined
}

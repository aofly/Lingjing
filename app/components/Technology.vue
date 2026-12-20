<script setup lang="ts">
const { data } = await useLazyFetch<Record<string, (number | null)[]>>('/technology.json', {
  server: false,
})
const metric = ref(1),
  org = ref(''),
  domain = ref(''),
  weight = ref(''),
  from = ref(''),
  to = ref('')
const explanations = [
  '参数是模型学习的数值，参数量不直接等于能力。',
  'FLOP 表示训练所需的浮点运算总量，包含 Epoch 估算。',
  '不同领域的数据计量单位可能不同，请结合任务和档案中的原始说明阅读。',
  '按 2023 年美元估计的训练计算开支，不含 API 调用费用。',
  '训练所用的小时数。',
  '每次计算实际参与的参数量，可能小于模型总参数量。',
]
const points = computed(() =>
  models.flatMap((m) => {
    const n = data.value?.[m.id]?.[metric.value]
    if (
      !n ||
      n <= 0 ||
      !m.date ||
      (from.value && m.date < from.value) ||
      (to.value && m.date > to.value) ||
      (domain.value && !splitList(m.domain).includes(domain.value)) ||
      (org.value && !splitList(m.org).includes(org.value)) ||
      (weight.value && m.weight !== weight.value)
    )
      return []
    return [
      {
        value: [m.date, n],
        id: m.id,
        tip:
          m.name +
          '\n' +
          m.date +
          ' · ' +
          (m.brand || '机构未知') +
          '\n' +
          metrics[metric.value] +
          '   ' +
          num(n),
        itemStyle: {
          color: m.weight === 'Yes' ? '#08aa8e' : m.weight === 'No' ? '#4577ef' : '#98a3b6',
        },
      },
    ]
  }),
)
const options = computed(() => ({
  xAxis: { type: 'time' },
  yAxis: { type: 'log', axisLabel: { formatter: compact } },
  series: [{ type: 'scatter', data: points.value, symbolSize: 7, itemStyle: { opacity: 0.62 } }],
}))
</script>
<template>
  <section class="chapter" id="tech">
    <div class="section-head">
      <h2>技术演进</h2>
      <NuxtLink v-if="$route.path === '/'" to="/timeline#tech">进化史 →</NuxtLink>
    </div>
    <div class="controls">
      <select v-model="metric" aria-label="技术指标">
        <option v-for="(title, i) in metrics" :value="i">{{ title }}</option>
      </select>
      <select v-model="domain" aria-label="技术领域">
        <option value="">全部领域</option>
        <option v-for="d in categories" :value="d">{{ labels[d] || d }}</option>
      </select>
      <select v-model="org" aria-label="技术机构">
        <option value="">全部机构</option>
        <option v-for="o in organizations">{{ o }}</option>
      </select>
      <select v-model="weight" aria-label="技术权重">
        <option value="">全部权重状态</option>
        <option value="Yes">开放权重</option>
        <option value="No">未开放权重</option>
      </select>
      <input type="date" v-model="from" aria-label="技术开始" /> 至
      <input type="date" v-model="to" aria-label="技术结束" />
    </div>
    <p class="hint">
      {{
        explanations[metric]
      }}
      纵轴为对数刻度，相邻主刻度代表相同倍数，仅显示有发布日期和正数单值的记录。
    </p>
    <div class="legend">
      <strong>{{ num(points.length) }} 条</strong
      ><span><i style="background: #08aa8e" />开放权重</span
      ><span><i style="background: #4577ef" />未开放权重</span
      ><span><i style="background: #98a3b6" />未披露</span>
    </div>
    <ResearchPlot
      v-if="points.length"
      :options="options"
      @select="(id) => navigateTo('/model/' + id)"
    />
    <div class="empty" v-else>{{ data ? '没有符合条件的记录' : '正在加载技术数据…' }}</div>
    <Credit source="models" />
  </section>
</template>

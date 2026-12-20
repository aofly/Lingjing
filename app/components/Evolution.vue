<script setup lang="ts">
const props = defineProps<{ rows: Score[]; metric: string; source: Board; snapshot?: Snapshot }>()
const mode = ref('record'),
  basis = ref('date'),
  start = ref(''),
  end = ref('')
const canRun = computed(() => props.rows.some((r) => r.runs[props.metric]?.started))
watch(
  () => [props.metric, props.source, props.snapshot],
  () => {
    basis.value = 'date'
    start.value = ''
    end.value = ''
  },
)
const prefix = ref('')
const timed = computed(() =>
  props.rows
    .map((row) => {
      const run = row.runs[props.metric]
      const day = basis.value === 'date' ? row.date : displayTime(run?.started).slice(0, 10)
      return { day, row, value: row.scores[props.metric]! }
    })
    .filter(
      (p) =>
        /^\d{4}-/.test(p.day) &&
        p.row.name.toLowerCase().startsWith(prefix.value.trim().toLowerCase()) &&
        (!start.value || p.day >= start.value) &&
        (!end.value || p.day <= end.value),
    )
    .sort((a, b) => a.day.localeCompare(b.day) || b.value - a.value),
)
const group = (r: Score) =>
  mode.value === 'record'
    ? '全球'
    : mode.value === 'weight'
      ? weightName(r.weight || byId.get(r.model || '')?.weight)
      : r.brand || '机构未知'
const groups = computed(() => distinct(timed.value.map((p) => group(p.row))))
const color = (s: string) =>
  s === '全球'
    ? '#3268fa'
    : s === '开放权重'
      ? '#0bae8c'
      : s === '未开放权重'
        ? '#8461eb'
        : s === '未披露'
          ? '#919bad'
          : hue(s)
const records = computed(() => {
  const last = new Map<string, number>()
  return timed.value.filter((p) => {
    const k = group(p.row)
    if (p.value <= (last.get(k) ?? -Infinity)) return false
    last.set(k, p.value)
    return true
  })
})
const options = computed(() => {
  const data = (p: (typeof timed.value)[number]) => ({
    value: [p.day, p.value],
    id: p.row.model,
    tip:
      p.row.name +
      '\n' +
      (p.row.org || '机构未知') +
      ' · ' +
      p.day +
      '\n' +
      metricTitle(props.metric) +
      '   ' +
      scoreText(p.value),
    itemStyle: { color: mode.value === 'record' ? hue(p.row.brand) : color(group(p.row)) },
  })
  return {
    xAxis: { type: 'time' },
    yAxis: { type: 'value', scale: true },
    series: [
      { type: 'scatter', symbolSize: 9, data: timed.value.map(data), itemStyle: { opacity: 0.72 } },
      ...groups.value.map((g) => ({
        type: 'line',
        step: 'end',
        symbol: 'circle',
        symbolSize: 7,
        silent: true,
        lineStyle: { width: 2, color: color(g) },
        data: records.value.filter((p) => group(p.row) === g).map(data),
      })),
    ],
  }
})
</script>
<template>
  <section id="evolution" class="chapter">
    <div class="section-head">
      <h2>全球智能演进</h2>
      <div class="switcher">
        <button
          v-for="(v, k) in { record: '全球纪录', brand: '厂商路线', weight: '权重开放性' }"
          :aria-pressed="mode === k"
          @click="mode = k"
        >
          {{ v }}
        </button>
      </div>
    </div>
    <div class="controls">
      <input
        type="search"
        v-model="prefix"
        aria-label="按名称前缀探索模型系列"
        placeholder="模型系列前缀，如 Claude"
      />
      <select v-model="basis" aria-label="时间含义">
        <option value="date">按模型发布日期</option>
        <option value="run" :disabled="!canRun">按单项实测日</option>
      </select>
      <input type="date" aria-label="演进开始" v-model="start" /> 至
      <input type="date" aria-label="演进结束" v-model="end" />
      <span class="muted">{{ metricTitle(metric) }} · {{ timed.length }} 个观测</span>
    </div>
    <p class="hint">
      {{
        basis === 'date'
          ? '把当前榜单的分数放回模型发布日期，不代表当日评测结果。'
          : '按评测运行开始时间（北京时间）排列，仅含已披露时间的单项。'
      }}阶梯线标记所选范围内的得分新高。系列按名称前缀筛选，保留各版本和配置。
    </p>
    <div v-if="mode !== 'record'" class="legend">
      <span v-for="g in groups"><i :style="{ background: color(g) }" />{{ g }}</span>
    </div>
    <ResearchPlot
      v-if="timed.length"
      :options="options"
      @select="(id) => navigateTo('/model/' + id)"
    />
    <p v-else class="empty">该时间范围没有可用观测</p>
    <details v-if="records.length" class="fold">
      <summary>查看 {{ records.length }} 次纪录与突破</summary>
      <div class="scroll">
        <table>
          <tbody>
            <tr v-for="p in records.slice().reverse()">
              <td>{{ p.day }}</td>
              <td>{{ group(p.row) }}</td>
              <td>
                <NuxtLink v-if="p.row.model" :to="'/model/' + p.row.model"
                  >{{ p.row.name }} ↗</NuxtLink
                ><span v-else>{{ p.row.name }}</span>
              </td>
              <td>{{ scoreText(p.value) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
    <Credit :source="source" :snapshot="snapshot" />
  </section>
</template>

<script setup lang="ts">
const props = defineProps<{ rows: Score[]; metric: string; source: Board }>()
const mode = ref<'input' | 'output' | 'pair'>('input')
const { data, error } = await useLazyFetch<Price[]>('/prices.json', { server: false })
const dots = computed(() => {
  const prices = new Map(data.value?.map((p) => [p.model, p]))
  return props.rows
    .flatMap((r) => {
      const p = prices.get(r.model)
      if (!r.model || !p) return []
      const x = mode.value === 'output' ? p.output : p.input
      const y = mode.value === 'pair' ? p.output : r.scores[props.metric]
      if (x == null || x <= 0 || y == null || (mode.value === 'pair' && y <= 0)) return []
      return [
        {
          value: [x, y],
          id: r.model,
          tip:
            r.name +
            '\n' +
            p.route +
            '\n输入 ' +
            money(p.input) +
            ' · 输出 ' +
            money(p.output) +
            '\n' +
            metricTitle(props.metric) +
            '  ' +
            scoreText(r.scores[props.metric]),
          itemStyle: { color: hue(r.brand) },
          name: r.name,
        },
      ]
    })
    .sort((a, b) => a.value[0]! - b.value[0]! || b.value[1]! - a.value[1]!)
})
const frontier = computed(() => {
  let peak = -Infinity
  return dots.value.filter((p) => {
    if (p.value[1]! <= peak) return false
    peak = p.value[1]!
    return true
  })
})
const options = computed(() => ({
  xAxis: { type: 'log', axisLabel: { formatter: money } },
  yAxis:
    mode.value === 'pair'
      ? { type: 'log', axisLabel: { formatter: money } }
      : { type: 'value', scale: true },
  series: [
    { type: 'scatter', symbolSize: 11, data: dots.value, itemStyle: { opacity: 0.76 } },
    ...(mode.value === 'pair'
      ? []
      : [
          {
            type: 'line',
            step: 'end',
            labelLayout: { hideOverlap: true },
            data: frontier.value.map((p, i) => ({
              ...p,
              label: {
                show: true,
                formatter: p.name,
                position: i === frontier.value.length - 1 ? 'left' : 'top',
                fontSize: 11,
                color: '#5283dc',
              },
            })),
            symbol: 'circle',
            symbolSize: 9,
            lineStyle: { color: '#477af5', type: 'dashed' },
          },
        ]),
  ],
}))
</script>
<template>
  <section class="chapter" id="price">
    <div class="section-head">
      <h2>模型能力与价格</h2>
      <div class="switcher">
        <button
          v-for="(title, k) in { input: '输入价格', output: '输出价格', pair: '输入与输出' }"
          :aria-pressed="mode === k"
          @click="mode = k"
        >
          {{ title }}
        </button>
      </div>
    </div>
    <p class="hint">
      {{
        mode === 'pair'
          ? '横轴为输入价、纵轴为输出价，均为对数刻度。'
          : '横轴为' +
            (mode === 'input' ? '输入' : '输出') +
            '价（对数刻度），纵轴为' +
            metricTitle(metric) +
            '。阶梯线表示该预算内的最高得分。'
      }}
      仅含可关联且所选价格为正的记录，按基础模型匹配，推理配置和实际账单可能不同。
    </p>
    <ResearchPlot
      v-if="dots.length"
      :options="options"
      @select="(id) => navigateTo('/model/' + id)"
    />
    <p class="empty" v-else>
      {{ error ? '价格加载失败' : data ? '当前筛选没有可比价格' : '加载价格…' }}
    </p>
    <div class="legend" v-if="mode !== 'pair'">
      <strong>价格前沿</strong
      ><NuxtLink class="chip" v-for="p in frontier" :to="'/model/' + p.id"
        >{{ p.name }} · {{ money(p.value[0]) }}</NuxtLink
      >
    </div>
    <p class="credit">
      <a href="https://openrouter.ai/api/v1/models">OpenRouter ↗</a> 每百万 Token 美元标价 ·
      {{ priceTime }} · {{ credits[source][0] }} · {{ dots.length }} 条
    </p>
  </section>
</template>

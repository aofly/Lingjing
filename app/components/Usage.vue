<script setup lang="ts">
const props = defineProps<{ full?: boolean }>()
const { data, error } = await useLazyFetch<Traffic[]>('/usage.json', { server: false })
const share = ref(false)
const daily = manifest.usage.version === 'v1'
const period = ref(daily ? 'daily' : 'week'),
  day = ref(manifest.usage.span[1] || ''),
  byOrg = ref(false),
  tracked = ref<string[]>([])
const dates = computed(() => distinct((data.value || []).map((r) => r.date)).sort())
const filtered = computed(() => (data.value || []).filter((r) => r.period === period.value))
function group(list: Traffic[]) {
  if (!byOrg.value) return list
  const sums = new Map<string, Traffic>()
  for (const r of list) {
    const k = r.date + r.brand
    const prev = sums.get(k)
    if (prev) prev.tokens += r.tokens
    else sums.set(k, { ...r, name: r.brand, model: undefined, change: '' })
  }
  return [...sums.values()].sort((a, b) => b.tokens - a.tokens)
}
const grouped = computed(() => group(filtered.value))
const current = computed(() => grouped.value.filter((r) => r.date === day.value))
const total = computed(() => current.value.reduce((s, r) => s + r.tokens, 0))
const previous = computed(() =>
  grouped.value.filter((r) => r.date === dates.value[dates.value.indexOf(day.value) - 1]),
)
const leaders = computed(() =>
  current.value.filter((r) => r.name !== 'other').slice(0, props.full ? 50 : 6),
)
const change = (r: Traffic) => {
  if (!daily) return r.change === 'new' ? '新上榜' : r.change || '—'
  if (byOrg.value) return '—'
  const n = previous.value.find((x) => x.name === r.name)?.tokens
  if (!n) return '—'
  return ((r.tokens / n - 1) * 100).toFixed(1) + '%'
}
const options = computed(() => {
  const lines = tracked.value.length ? tracked.value : leaders.value.slice(0, 4).map((r) => r.name)
  const totals = new Map<string, number>()
  for (const r of filtered.value) totals.set(r.date, (totals.get(r.date) || 0) + r.tokens)
  const lookup = new Map(grouped.value.map((r) => [r.date + r.name, r.tokens]))
  return {
    xAxis: { type: 'time' },
    yAxis: { type: 'value', axisLabel: { formatter: compact } },
    series: lines.map((name, i) => ({
      type: 'line',
      symbolSize: 6,
      showSymbol: false,
      itemStyle: { color: palette[i % palette.length] },
      name,
      data: dates.value.map((date) => {
        const raw = lookup.get(date + name)
        const n =
          share.value && raw != null && totals.get(date)
            ? +((raw / totals.get(date)!) * 100).toFixed(3)
            : raw
        return {
          value: [date, n ?? null],
          tip: name + '\n' + date + '   ' + (n != null ? num(n) + (share.value ? '%' : '') : '—'),
        }
      }),
    })),
    tooltip: { trigger: 'axis', confine: true, renderMode: 'richText' },
  }
})
watch(byOrg, () => (tracked.value = []))
</script>
<template>
  <section class="chapter" id="usage">
    <div class="section-head">
      <h2>{{ full ? 'Token 使用量排行' : '模型使用热度' }}</h2>
      <div class="switcher">
        <button :aria-pressed="!byOrg" @click="byOrg = false">按模型</button
        ><button :aria-pressed="byOrg" @click="byOrg = true">按厂商</button>
      </div>
      <NuxtLink v-if="!full" to="/usage">完整热度 →</NuxtLink>
    </div>
    <div class="controls">
      <select v-if="daily" v-model="day" aria-label="统计日">
        <option v-for="d in dates.slice().reverse()">{{ d }}</option>
      </select>
      <select v-else v-model="period" aria-label="统计周期">
        <option v-for="p in ['day', 'week', 'month']" :value="p">近 {{ periodName[p] }}</option>
      </select>
      <span class="muted"
        >{{ daily ? '公开 Top 50 与其他模型合计' : '公开 Top 10 · 近似值' }} · {{ day }} UTC</span
      >
    </div>
    <p class="hint">
      {{ credits.usage[3] }} {{ byOrg ? '按上榜记录的作者标识汇总，仅反映上榜部分。' : '' }}
    </p>
    <div class="traffic" v-if="leaders.length">
      <div class="usage-row muted">
        <span>序</span><span>{{ byOrg ? '作者' : '模型' }}</span
        ><span class="track">相对用量</span><span>Token</span
        ><span>{{ daily ? '用量占比' : '榜内占比' }}</span
        ><span>环比</span>
      </div>
      <div class="usage-row" v-for="(r, i) in leaders" :key="r.name">
        <span class="muted">{{ i + 1 }}</span>
        <div class="flex gap-2 items-center">
          <Logo :model="r" /><NuxtLink v-if="r.model" :to="'/model/' + r.model">{{
            r.name
          }}</NuxtLink
          ><span v-else>{{ r.name }}</span>
        </div>
        <div class="track">
          <div
            :style="{
              background: hue(r.brand),
              width: (r.tokens / leaders[0]!.tokens) * 100 + '%',
            }"
          />
        </div>
        <b :title="num(r.tokens)">{{ compact(r.tokens) }}</b><span
          >{{ ((100 * r.tokens) / total).toFixed(1) }}%</span
        >
        <span :class="{ gain: !change(r).startsWith('-') && change(r) !== '—' }">{{
          change(r)
        }}</span>
      </div>
    </div>
    <div v-else class="empty">{{ error ? '热度数据未能加载' : '正在加载…' }}</div>
    <p class="hint">
      {{
        daily
          ? '占比分母包含 other 汇总项。未上榜日留空，不能视为零。'
          : '占比分母仅为该窗口前十名的用量之和。环比来自官方上一等长窗口，各窗口有重叠，不能相加。'
      }}
      B = 十亿，T = 万亿。
    </p>
    <div v-if="full && daily && dates.length > 1" class="chapter">
      <div class="section-head">
        <h2>每日使用趋势</h2>
        <div class="switcher">
          <button @click="share = false" :aria-pressed="!share">Token</button
          ><button @click="share = true" :aria-pressed="share">用量占比 %</button>
        </div>
        <Picker
          label="跟踪对象"
          v-model="tracked"
          :options="distinct(grouped.map((r) => r.name)).map((id) => ({ id, title: id }))"
        />
      </div>
      <div class="legend">
        <span v-for="(s, i) in options.series"
          ><i :style="{ background: s.itemStyle.color }" />{{ s.name }}</span
        >
      </div>
      <ResearchPlot :options="options" />
    </div>
    <p class="notice" v-if="full && !daily">
      当前只有一个截止日，无法绘制连续历史。官方日榜 API 需要密钥，可提供自 2025-01-01 起的每日前 50
      名及其他模型合计。
    </p>
    <Credit source="usage" />
    <p class="hint">
      Source: OpenRouter (openrouter.ai/rankings), as of
      {{ manifest.usage.upstream || manifest.usage.span[1] }}. CC BY 4.0
    </p>
  </section>
</template>

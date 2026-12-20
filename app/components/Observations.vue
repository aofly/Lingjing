<script setup lang="ts">
const props = defineProps<{ items: Model[]; diff?: boolean }>()
const { data, error } = await useLazyAsyncData(
  'observations',
  async () => {
    const scores = await Promise.all(
      boards
        .filter((k) => manifest[k].count)
        .map(async (k) => ({ k, rows: await $fetch<Score[]>('/' + k + '.json') })),
    )
    const usage = await $fetch<Traffic[]>('/usage.json')
    return { scores, usage }
  },
  { server: false },
)
const tables = computed(() =>
  data.value?.scores.map(({ k, rows }) => {
    const matches = props.items.map((m) => rows.filter((r) => r.model === m.id))
    const fields = distinct(matches.flat().flatMap((r) => Object.keys(r.scores)))
    return { k, fields, matches }
  }),
)
const periods = computed(() => distinct(data.value?.usage.map((r) => r.period) || []))
const usageFor = (m: Model, p: string) =>
  data.value?.usage.filter(
    (r) => r.date === manifest.usage.span[1] && r.period === p && r.model === m.id,
  ) || []
</script>
<template>
  <section class="chapter">
    <div class="section-head"><h2>能力评测</h2></div>
    <p v-if="error" class="warn">关联数据加载失败</p>
    <template v-for="t in tables">
      <Credit :source="t.k" />
      <div class="scroll" v-if="t.fields.length">
        <table class="pair">
          <thead>
            <tr>
              <th>独立指标</th>
              <th v-for="m in items">{{ m.name }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="field in t.fields">
              <td>{{ metricTitle(field) }}</td>
              <td v-for="matches in t.matches">
                <template v-for="r in matches"
                  ><p v-if="r.scores[field] != null">
                    <small v-if="matches.length > 1">{{ r.name }} · </small
                    ><b>{{ r.scores[field] }}</b>
                    <small v-if="r.ci && field === 'ECI'"> 可信区间 {{ r.ci.join(' – ') }}</small>
                    <small v-if="r.runs[field]"
                      >{{ r.runs[field]!.version }} · 实测
                      {{ displayTime(r.runs[field]!.started) }} · ID {{ r.runs[field]!.id }}</small
                    >
                  </p></template
                >
                <span v-if="!matches.some((r) => r.scores[field] != null)">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="hint">暂无可靠关联的评分。</p>
    </template>
    <div class="section-head"><h2>平台使用量</h2></div>
    <Credit source="usage" />
    <div class="scroll">
      <table class="pair">
        <thead>
          <tr>
            <th>Token</th>
            <th v-for="m in items">{{ m.name }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in periods">
            <td>{{ periodName[p] }}</td>
            <td v-for="m in items">
              {{
                usageFor(m, p)
                  .map((r) => compact(r.tokens) + ' · #' + r.rank)
                  .join(' / ') || '—'
              }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="hint">
      Source: OpenRouter (openrouter.ai/rankings), as of
      {{ manifest.usage.upstream || manifest.usage.span[1] }}.
      仅限平台上榜记录，未匹配或未上榜均留空。
    </p>
  </section>
</template>

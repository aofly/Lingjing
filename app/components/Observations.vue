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
    const prices = await $fetch<Price[]>('/prices.json')
    return { scores, usage, prices }
  },
  { server: false },
)
const priceFor = (id: string) => data.value?.prices.find((p) => p.model === id)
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
    <template v-if="items.some((m) => priceFor(m.id))">
      <div class="section-head"><h2>API 价格</h2></div>
      <div class="scroll">
        <table class="pair">
          <thead>
            <tr>
              <th>每百万 Token</th>
              <th v-for="m in items">{{ m.name }}</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>输入</td>
              <td v-for="m in items">{{ money(priceFor(m.id)?.input) }}</td>
            </tr>
            <tr>
              <td>输出</td>
              <td v-for="m in items">{{ money(priceFor(m.id)?.output) }}</td>
            </tr>
            <tr>
              <td>上下文 · Token</td>
              <td v-for="m in items">
                {{ priceFor(m.id)?.context ? num(priceFor(m.id)!.context) : '—' }}
              </td>
            </tr>
            <tr>
              <td>输入 → 输出</td>
              <td v-for="m in items">
                {{ modalities(priceFor(m.id)?.inputs) }} → {{ modalities(priceFor(m.id)?.outputs) }}
              </td>
            </tr>
            <tr>
              <td>平台收录日 · UTC</td>
              <td v-for="m in items">{{ priceFor(m.id)?.listed || '—' }}</td>
            </tr>
            <tr>
              <td>平台权重标注</td>
              <td v-for="m in items">{{ weightName(priceFor(m.id)?.weight) }}</td>
            </tr>
            <tr>
              <td>服务路由</td>
              <td v-for="m in items">
                <a
                  v-if="priceFor(m.id)"
                  class="blue"
                  :href="'https://openrouter.ai/' + priceFor(m.id)!.route"
                  >{{ priceFor(m.id)?.route }} ↗</a
                ><span v-else>—</span>
                <a
                  class="blue"
                  v-if="priceFor(m.id)?.card"
                  :href="'https://huggingface.co/' + priceFor(m.id)?.card"
                  >模型卡 ↗</a
                >
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="credit">OpenRouter · 美元基础标价 · {{ priceTime }} 北京时间</p></template
    >
    <div class="section-head"><h2>能力评测</h2></div>
    <p v-if="error" class="warn">关联数据加载失败</p>
    <template v-for="t in tables"
      ><template v-if="t.fields.length">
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
                      ><b>{{ scoreText(r.scores[field]) }}</b>
                      <small v-if="r.ci && field === 'ECI'">
                        可信区间 {{ r.ci.map(scoreText).join(' – ') }}</small
                      >
                      <small v-if="r.boardDate">
                        · {{ r.boardDate }} · #{{ r.ranks?.[field] }} · {{ r.votes }} 票 ·
                        {{ r.license }} · 区间 {{ r.ci?.map(scoreText).join(' – ') }}</small
                      >
                      <small
                        v-if="r.performance && field === 'artificial_analysis_intelligence_index'"
                      >
                        · 输出 {{ r.performance.mean_output_tokens_per_second ?? '—' }} Token/s · 首
                        Token {{ r.performance.mean_time_to_first_token_seconds ?? '—' }} 秒 ·
                        百万输入 / 输出 {{ money(r.pricing?.price_1m_input_tokens) }} /
                        {{ money(r.pricing?.price_1m_output_tokens) }}</small
                      >
                      <small v-if="r.runs[field]"
                        >{{ r.runs[field]!.version }} · 实测
                        {{ displayTime(r.runs[field]!.started) }}</small
                      >
                    </p></template
                  >
                  <span v-if="!matches.some((r) => r.scores[field] != null)">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </template>
    <p v-if="tables && !tables.some((t) => t.fields.length)" class="hint">
      暂无可确认的综合榜成绩。
    </p>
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

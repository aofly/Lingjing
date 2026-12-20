<script setup lang="ts">
import { ChevronRight, Bookmark, GitCompareArrows, ExternalLink, Check } from 'lucide-vue-next'
const route = useRoute()
const model = byId.get(String(route.params.slug).replace('--', '/'))
if (!model) throw createError({ statusCode: 404, statusMessage: 'Model not found' })
const m = model
const { compare, save, selection, saved } = useLibrary()
const entry = epochById.get(m.id)
const measured = indicatorKeys.filter((k) => entry?.runs[k])
const lineage = m.family ? historyOf(m.family) : []
const related = recommended
  .filter((x) => x.id !== m.id && x.domain === m.domain && x.family !== m.family && x.official)
  .slice(0, 3)
const details = [
  ['领域', domains[m.domain]],
  ['品牌', m.brand],
  ['系列', m.family || '—'],
  ...(m.series && m.series !== m.family ? [['产品线', m.series]] : []),
  ['输入', modes(m.inputs)],
  ['输出', modes(m.outputs)],
  ['权重', weightStatus(m)],
  ...(features(m).length ? [['平台功能', features(m).join('、')]] : []),
]
const scores = (Object.keys(metrics) as Metric[]).filter((field) => m[field] !== null)
const about = summary(m)
useSeoMeta({
  title: m.name + ' 能力与演进',
  description: about,
  ogTitle: m.name + ' · 灵境',
  ogDescription: about,
})
useHead({
  script: [
    {
      type: 'application/ld+json',
      textContent: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'SoftwareApplication',
        name: m.name,
        applicationCategory: 'AI model',
        identifier: m.id,
        description: about,
        author: { '@type': 'Organization', name: m.provider },
        sameAs: m.official || (m.listed ? 'https://openrouter.ai/' + m.route : undefined),
        citation: entry ? 'https://epoch.ai/eci' : undefined,
        ...(m.event === '发布' && m.released ? { datePublished: m.released } : {}),
      }).replaceAll('<', '\\u003c'),
    },
  ],
})
</script>
<template>
  <div class="wrap">
    <div class="crumb flex items-center gap-2 muted">
      <NuxtLink to="/models">模型库</NuxtLink><ChevronRight :size="16" />{{ m.name }}
    </div>
    <div class="profile flex items-center gap-5 flex-wrap">
      <Logo :model="m" />
      <div>
        <h1>{{ m.name }}</h1>
        <p class="muted mt-1">{{ m.provider }} · {{ domains[m.domain] }}</p>
      </div>
      <div class="flex gap-3 ml-auto">
        <button class="btn" @click="save(m.id)">
          <Bookmark :fill="saved.includes(m.id) ? 'currentColor' : 'none'" />{{
            saved.includes(m.id) ? '已收藏' : '收藏'
          }}
        </button>
        <button class="btn primary" @click="compare(m.id)">
          <Check v-if="selection.includes(m.id)" /><GitCompareArrows v-else />{{
            selection.includes(m.id) ? '移出对比' : '加入对比'
          }}
        </button>
      </div>
    </div>
    <p class="description">{{ summary(m) }}</p>
    <div class="cols detail-grid">
      <div class="stack">
        <section class="panel pad">
          <h2>能力与定位</h2>
          <div class="tags" v-if="m.tags.length">
            <span v-for="tag in m.tags" :key="tag">{{ tag }}</span>
          </div>
          <dl>
            <div v-for="[label, value] in details" :key="label">
              <dt>{{ label }}</dt>
              <dd>{{ value }}</dd>
            </div>
          </dl>
        </section>
        <div class="flex flex-wrap gap-4 blue">
          <NuxtLink :to="{ path: '/models', query: { brand: m.brand } }"
            >查看 {{ m.brand }} 全部模型 →</NuxtLink
          >
          <NuxtLink
            v-if="m.released"
            :to="{
              path: '/',
              query: { y: 'domain', focus: m.id, field: m.domain },
              hash: '#panorama',
            }"
            >定位官方事件 ↗</NuxtLink
          >
        </div>
        <section v-if="entry" class="panel pad">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <h2>Epoch 能力评测</h2>
            <NuxtLink class="blue" :to="inPanorama(m.id)">在全景图定位 ↗</NuxtLink>
          </div>
          <p class="muted mt-3">{{ entry.name }} · {{ entry.series }} 产品线</p>
          <NuxtLink :to="inPanorama(m.id)" class="flex items-baseline gap-4 mt-4 flex-wrap">
            <strong class="text-3xl blue">ECI {{ metricText(entry, 'eci') }}</strong>
            <span class="muted" v-if="entry.ci">估计区间 {{ entry.ci.join(' – ') }}</span>
          </NuxtLink>
          <dl>
            <div v-for="k in measured" :key="k">
              <dt>
                <NuxtLink :to="inPanorama(m.id, k)" class="blue"
                  >{{ indicators[k][0] }} ↗</NuxtLink
                >
              </dt>
              <dd>{{ metricText(entry, k) }}</dd>
            </div>
          </dl>
          <details v-if="measured.length" class="mt-4">
            <summary class="cursor-pointer">受测配置与原始记录</summary>
            <div v-for="k in measured" :key="k" class="mt-4 text-sm wrap-anywhere">
              <b>{{ indicators[k][1].split(' · ')[0] }}</b> · {{ entry.runs[k]!.version }}
              <p class="muted">
                {{ entry.runs[k]!.started?.slice(0, 10) || '测试日期未知' }} · ID
                {{ entry.runs[k]!.id }}
              </p>
            </div>
          </details>
          <p class="footnote">
            Epoch AI · {{ epochDay }}。ECI 为综合指数，单项为独立原始均分。<NuxtLink
              to="/about#epoch"
              class="blue"
              >评测口径</NuxtLink
            >
          </p>
        </section>
        <section v-if="scores.length" class="panel pad">
          <h2 class="mb-4">Artificial Analysis 评测</h2>
          <NuxtLink v-for="s in scores" :key="s" :to="'/rankings?metric=' + s" class="meter">
            <span>{{ metrics[s] }}</span
            ><i><em :style="{ width: Math.min(m[s]!, 100) + '%' }"></em></i><b>{{ m[s] }}</b>
          </NuxtLink>
          <p class="footnote">
            Artificial Analysis 指数，由 OpenRouter 提供。各项独立计分，数值非百分比。
          </p>
        </section>
      </div>
      <div class="stack">
        <section v-if="lineage.length > 1" class="panel pad">
          <div class="flex items-center justify-between gap-2">
            <h2>{{ m.family }} 系列演进</h2>
            <NuxtLink class="blue" :to="{ path: '/timeline', query: { family: m.family } }"
              >进化史 →</NuxtLink
            >
          </div>
          <p class="muted my-4 text-sm">同系列代表节点，按官方时间排列。</p>
          <NuxtLink
            class="lineage"
            :class="{ here: x.id === m.id }"
            v-for="x in lineage"
            :key="x.id"
            :to="detail(x)"
          >
            <time>{{ displayDate(x) }}</time
            ><b>{{ x.name }}</b
            ><span>{{ x.tags[0] }}</span>
          </NuxtLink>
        </section>
        <section class="panel pad">
          <h2>资料来源</h2>
          <dl>
            <div v-if="m.official">
              <dt>官方时间 · {{ m.event || '待核实' }}</dt>
              <dd>{{ m.released || '日期待核实' }}</dd>
            </div>
            <div v-if="entry">
              <dt>Epoch 模型日期</dt>
              <dd>{{ entry.date }}</dd>
            </div>
            <div v-if="m.listed">
              <dt>OpenRouter 上架</dt>
              <dd>{{ m.listed }}</dd>
            </div>
          </dl>
          <div class="mt-4 flex gap-5 flex-wrap blue">
            <a v-if="entry" href="https://epoch.ai/eci">Epoch AI ↗</a>
            <a v-if="entry" :href="epochSource">上游评测包 ↗</a>
            <a
              v-if="m.official"
              :href="m.official"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-1"
              >官方资料 <ExternalLink :size="15"
            /></a>
            <a
              v-if="m.dateSource"
              :href="m.dateSource"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-1"
              >日期出处 <ExternalLink :size="15"
            /></a>
            <a
              v-if="m.listed"
              :href="'https://openrouter.ai/' + m.route"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-1"
              >平台资料 <ExternalLink :size="15"
            /></a>
          </div>
          <p v-if="m.listed" class="muted mt-4 text-sm">
            平台快照 {{ updated }} ·
            {{
              m.official ? '接口规格和评测按平台版本记录。' : '平台补充条目，官方发布时间待核实。'
            }}
          </p>
        </section>
      </div>
    </div>
    <details v-if="m.listed" class="panel pad mt-5 secondary">
      <summary>平台规格与参考费用</summary>
      <div class="cols detail-grid mt-5">
        <div>
          <dl>
            <div v-if="m.context">
              <dt>上下文窗口</dt>
              <dd>{{ m.context.toLocaleString('en-US') }} tokens</dd>
            </div>
            <div v-if="m.limit">
              <dt>最大输出</dt>
              <dd>{{ m.limit.toLocaleString('en-US') }} tokens</dd>
            </div>
            <div v-if="m.input !== null">
              <dt>输入 / 百万 Token</dt>
              <dd>{{ money(m.input) }}</dd>
            </div>
            <div v-if="m.output !== null">
              <dt>输出 / 百万 Token</dt>
              <dd>{{ money(m.output) }}</dd>
            </div>
            <div v-if="m.request">
              <dt>每次请求</dt>
              <dd>{{ money(m.request) }}</dd>
            </div>
          </dl>
          <p class="mt-4 muted">
            {{
              m.variable ? '存在分档或分时定价。' : ''
            }}平台美元基准价，实际价格和可用性以服务商为准。
          </p>
        </div>
        <Costs v-if="m.input !== null" :items="[m]" />
      </div>
    </details>
    <template v-if="related.length">
      <h2 class="mt-10 mb-5">同领域的其他模型</h2>
      <div class="cards"><ModelCard v-for="other in related" :model="other" :key="other.id" /></div>
    </template>
  </div>
</template>

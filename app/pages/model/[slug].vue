<script setup lang="ts">
import { ChevronRight, Bookmark, GitCompareArrows, ExternalLink, Check } from 'lucide-vue-next'
const route = useRoute()
const model = byId.get(String(route.params.slug).replace('--', '/'))
if (!model) throw createError({ statusCode: 404, statusMessage: 'Model not found' })
const m = model
const { compare, save, selection, saved } = useLibrary()
const related = recommended.filter((x) => x !== m && x.provider === m.provider).slice(0, 3)
const details = [
  ['输入类型', modes(m.inputs)],
  ['输出类型', modes(m.outputs)],
  ['上下文窗口', m.context.toLocaleString('en-US') + ' tokens'],
  ['最大输出', m.limit ? m.limit.toLocaleString('en-US') + ' tokens' : '—'],
  ['开放权重', m.open ? '是' : '否'],
  ['平台上架', m.date],
  ['工具调用', m.tools ? '支持' : '未标注'],
  ['结构化输出', m.structured ? '支持' : '未标注'],
  ['深度推理', m.reasoning ? '支持' : '未标注'],
  ...(m.expiry ? [['预计下架', m.expiry]] : []),
]
const scores = (Object.keys(metrics) as Metric[]).filter((field) => m[field] !== null)
const about = summary(m) + '上下文窗口为 ' + m.context.toLocaleString('en-US') + ' tokens。'
useSeoMeta({
  title: m.name + ' 参数、评测与价格',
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
        sameAs: 'https://openrouter.ai/' + m.id,
      }).replaceAll('<', '\\u003c'),
    },
  ],
})
</script>
<template>
  <div class="wrap">
    <div class="crumb flex items-center gap-2 muted">
      <NuxtLink to="/">模型广场</NuxtLink><ChevronRight :size="16" />{{ m.name }}
    </div>
    <div class="profile flex items-center gap-5 flex-wrap">
      <Logo :model="m" />
      <div>
        <h1>{{ m.name }}</h1>
        <p class="muted mt-1">{{ m.provider }} · {{ m.id }}</p>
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
          <h2>模型规格</h2>
          <dl>
            <div v-for="[label, value] in details" :key="label">
              <dt>{{ label }}</dt>
              <dd>{{ value }}</dd>
            </div>
          </dl>
        </section>
        <section class="panel pad">
          <h2 class="mb-4">能力评测</h2>
          <p v-if="!scores.length" class="muted">当前快照暂未收录此模型的评测指数。</p>
          <NuxtLink v-for="s in scores" :key="s" :to="'/rankings?metric=' + s" class="meter">
            <span>{{ metrics[s] }}</span><i><em :style="{ width: Math.min(m[s]!, 100) + '%' }"></em></i
            ><b>{{ m[s] }}</b>
          </NuxtLink>
          <p class="footnote">
            Artificial Analysis 指数，由 OpenRouter 提供。各项独立计分，数值非百分比。
          </p>
        </section>
      </div>
      <div class="stack">
        <section class="panel pad">
          <h2>API 价格</h2>
          <dl>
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
            {{ m.variable ? '存在分档或分时定价。' : '' }}美元报价，实际价格及可用性以服务商为准。
          </p>
        </section>
        <Costs v-if="m.input !== null" :items="[m]" />
        <section class="panel pad">
          <h2>数据来源</h2>
          <p class="mt-4 muted">快照日期 {{ updated }}（UTC）</p>
          <div class="mt-4 flex gap-5 flex-wrap blue">
            <a
              :href="'https://openrouter.ai/' + m.id"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-1"
              >OpenRouter <ExternalLink :size="15"
            /></a>
            <NuxtLink to="/about">采集与评测说明</NuxtLink>
          </div>
        </section>
      </div>
    </div>
    <template v-if="related.length">
      <h2 class="mt-10 mb-5">来自 {{ m.provider }} 的更多模型</h2>
      <div class="cards"><ModelCard v-for="other in related" :model="other" :key="other.id" /></div>
    </template>
  </div>
</template>

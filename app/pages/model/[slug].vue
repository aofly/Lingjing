<script setup lang="ts">
definePageMeta({ key: (r) => r.path })
const route = useRoute()
const model = byId.get(String(route.params.slug))
if (!model) throw createError({ statusCode: 404, statusMessage: 'Model not found' })
const m = model
const { data: record, error } = await useAsyncData('profile-' + m.id, () => getProfile(m.id))
if (error.value || !record.value)
  throw createError({ statusCode: 500, statusMessage: 'Profile unavailable' })
const raw = record.value
import flags from '../../../generated/flags.json'
const home = ({ us: '美国', cn: '中国', fr: '法国', ca: '加拿大' } as Record<string, string>)[
  (flags as Record<string, string>)[m.brand] || ''
]
const origin: Record<string, string> = {
  prices: 'OpenRouter · 模型接口',
  arena: 'Arena · 官方排行榜',
  usage: 'OpenRouter · 平台热度',
  eci: 'Epoch AI · ECI',
  aa: 'Artificial Analysis',
}
const related = models.filter((x) => x.brand === m.brand && x.id !== m.id && m.brand).slice(0, 4)
useSeoMeta({
  title: m.name,
  description: [m.name, m.org, m.date, raw.Task].filter(Boolean).join(' · ').slice(0, 160),
})
useHead({
  script: [
    {
      type: 'application/ld+json',
      textContent: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'CreativeWork',
        name: m.name,
        datePublished: m.date || undefined,
        url: useRuntimeConfig().public.base + detail(m),
      }).replaceAll('<', '\\u003c'),
    },
  ],
})
</script>
<template>
  <div class="wrap profile">
    <div class="intro">
      <NuxtLink to="/models" class="blue">← 模型库</NuxtLink>
      <div class="flex gap-4 items-center flex-wrap mt-5">
        <Logo :model="m" />
        <h1>{{ m.name }}</h1>
        <ModelButtons :id="m.id" />
      </div>
      <p>
        {{ m.date || '发布日未披露' }} · {{ weightName(m.weight) }} ·
        {{
          splitList(m.country).map(region).join(' / ') ||
          (home ? '开发者归属 · ' + home : '地区未知')
        }}
        {{ m.frontier ? ' · Epoch 前沿模型' : '' }}
      </p>
      <div class="legend">
        <NuxtLink
          v-for="org in splitList(m.org)"
          class="chip"
          :to="{ path: '/models', query: { org } }"
          >{{ org }}</NuxtLink
        >
        <NuxtLink
          v-for="d in splitList(m.domain)"
          :to="{ path: '/models', query: { domain: d } }"
          >{{ labels[d] || d }}</NuxtLink
        >
      </div>
      <p v-if="raw.Source">
        档案来源 · {{ origin[raw.Source] }} {{ raw.License ? ' · ' + raw.License : '' }}
      </p>
      <Credit v-else source="models" />
      <NuxtLink
        v-if="['OpenAI', 'Anthropic', 'DeepSeek', 'Mistral AI', 'Cohere', 'xAI'].includes(m.brand)"
        :to="companyLink(m.brand)"
        class="blue"
        >{{ m.brand }} 产业数据 →</NuxtLink
      >
    </div>
    <template v-if="!raw.Source"
      ><h2>技术档案</h2>
      <dl class="spec">
        <template v-for="(title, k) in profileFields"
          ><template v-if="raw[k]"
            ><dt>{{ title }}</dt>
            <dd>
              {{ formatField(k, raw[k]) }}
            </dd></template
          ></template
        >
        <template v-if="raw.Link && /^https?:\/\//.test(raw.Link)"
          ><dt>Epoch 所列参考</dt>
          <dd>
            <a class="blue" :href="raw.Link" rel="noopener" target="_blank">{{ raw.Link }} ↗</a>
          </dd></template
        >
      </dl>
      <p class="hint">FLOP 为浮点运算总量，训练成本以 2023 年美元计，包含研究估算。</p></template
    >
    <Observations :items="[m]" />
    <section class="chapter" v-if="related.length">
      <h2>同一开发者的模型</h2>
      <div class="legend">
        <NuxtLink v-for="r in related" class="chip" :to="detail(r)">{{ r.name }}</NuxtLink>
      </div>
    </section>
  </div>
</template>

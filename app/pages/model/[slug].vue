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
const extra = Object.entries(raw).filter(
  ([k]) =>
    !(k in profileFields) &&
    ![
      'Model',
      'Organization',
      'Domain',
      'Country (of organization)',
      'Open model weights?',
      'Publication date',
      'Link',
    ].includes(k),
)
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
        {{ m.date || '日期未知' }} · {{ weightName(m.weight) }} ·
        {{ splitList(m.country).map(region).join(' / ') || '地区未知' }}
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
      <Credit source="models" />
    </div>
    <h2>技术档案</h2>
    <dl class="spec">
      <template v-for="(title, k) in profileFields"
        ><template v-if="raw[k]"
          ><dt>{{ title }}</dt>
          <dd>
            {{ k === 'Last modified' ? displayTime(raw[k]?.replace(' ', 'T')) : raw[k] }}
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
    <details v-if="extra.length" class="fold">
      <summary>更多原始字段</summary>
      <dl class="spec">
        <template v-for="[k, v] in extra"
          ><dt>{{ k }}</dt>
          <dd>{{ v }}</dd></template
        >
      </dl>
    </details>
    <p class="hint">FLOP 为浮点运算总量。训练成本以 2023 年美元计。该模型库未提供 API 调用价格。</p>
    <Observations :items="[m]" />
  </div>
</template>

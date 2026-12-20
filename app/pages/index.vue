<script setup lang="ts">
import { ArrowRight, Search, CornerDownLeft, ChevronRight, ArrowUpRight } from 'lucide-vue-next'
const world = picks('text')
const q = ref('')
const input = ref<HTMLInputElement>()
const focused = ref(false)
const family = ref('GPT')
const active = ref(-1)
const matches = computed(() => recommended.filter((m) => match(m, q.value.trim())).slice(0, 5))
const expanded = computed(() => !!(focused.value && q.value.trim()))
const families = ['GPT', 'Claude', 'Gemini', 'DeepSeek', 'Kimi', 'Qwen']
const releases = computed(() => historyOf(family.value).reverse().slice(0, 4))
function searchAll() {
  active.value = -1
  selectItem()
}
function selectItem() {
  const m = matches.value[active.value]
  navigateTo(m ? detail(m) : { path: '/models', query: { q: q.value.trim() } })
}
function shortcut(e: KeyboardEvent) {
  if (e.target instanceof HTMLElement && e.target.closest('#panorama')) return
  if (
    (e.key === '/' && document.activeElement !== input.value) ||
    ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k')
  ) {
    e.preventDefault()
    input.value?.focus()
  }
  if (e.key === 'Escape') input.value?.blur()
}
watch(q, () => {
  active.value = -1
})
onMounted(() => window.addEventListener('keydown', shortcut))
onBeforeUnmount(() => window.removeEventListener('keydown', shortcut))
const base = useRuntimeConfig().public.base
useSeoMeta({
  description:
    '在全球 AI 模型全景图上比较综合能力、科学推理、软件工程与数学表现。按品牌、系列和发布时间回看模型演进，查阅数据来源与受测版本。',
  ogTitle: '灵境 Lingjing · 看见智能的进化',
})
useHead({
  script: [
    {
      type: 'application/ld+json',
      textContent: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        name: '灵境 Lingjing',
        url: base,
        hasPart: {
          '@type': 'Dataset',
          name: '灵境全球模型全景 · Epoch AI 受测模型',
          description: '按 Epoch 模型日期关联综合指数与七个独立任务原始均分，提供测试版本和记录 ID。',
          creator: { '@type': 'Organization', name: 'Epoch AI', url: 'https://epoch.ai/' },
          license: 'https://creativecommons.org/licenses/by/4.0/',
          isBasedOn: epochSource,
          dateModified: epochDay,
          variableMeasured: indicatorKeys.map((k) => indicators[k][0]),
          distribution: {
            '@type': 'DataDownload',
            contentUrl: base + '/epoch.json',
            encodingFormat: 'application/json',
          },
        },
        mainEntity: {
          '@type': 'ItemList',
          itemListOrder: 'https://schema.org/ItemListUnordered',
          itemListElement: world.map((m, i) => ({
            '@type': 'ListItem',
            position: i + 1,
            name: m.name,
            url: base + detail(m),
          })),
        },
      }).replaceAll('<', '\\u003c'),
    },
  ],
})
</script>
<template>
  <div class="discovery">
    <section class="atlas">
      <div class="wrap">
        <div class="headline">
          <div class="eyebrow"><i />See Intelligence Evolve</div>
          <h1>看见智能的<span>进化</span></h1>
          <p>探索全球前沿 AI 模型，洞察能力差异与演进脉络。</p>
          <form
            class="spotlight"
            @submit.prevent="selectItem"
            @focusin="focused = true"
            @focusout="
              !($event.currentTarget as HTMLElement).contains($event.relatedTarget as Node) &&
              (focused = false)
            "
          >
            <Search :size="21" />
            <input
              ref="input"
              type="search"
              placeholder="搜索模型、开发者或能力…"
              aria-label="搜索模型、开发者或能力"
              v-model="q"
              @keydown.down.prevent="active = Math.min(active + 1, matches.length - 1)"
              @keydown.up.prevent="active = Math.max(active - 1, -1)"
            />
            <button type="submit" aria-label="前往模型库">
              <CornerDownLeft v-if="q" /><kbd v-else>/</kbd>
            </button>
            <div v-if="expanded" class="suggestions panel">
              <NuxtLink
                :class="{ hovered: active === i }"
                v-for="(m, i) in matches"
                :key="m.id"
                :to="detail(m)"
                @mousedown.prevent
              >
                <Logo :model="m" />{{ m.name }} <ChevronRight class="ml-auto" :size="15" />
              </NuxtLink>
              <button @mousedown.prevent type="button" @click="searchAll" class="blue">
                搜索全部模型 <ArrowRight :size="15" />
              </button>
            </div>
          </form>
        </div>
        <div class="planet" aria-label="全球代表模型">
          <img src="/globe.webp" class="earth" width="1610" height="840" fetchpriority="high" alt="" />
          <NuxtLink v-for="m in world" :key="m.id" :to="detail(m)" class="satellite">
            <div><Logo :model="m" /></div>
            <span>{{ m.name.split(' · ')[0] }}</span>
          </NuxtLink>
        </div>
      </div>
    </section>
    <div class="wrap">
      <Panorama />
      <section class="evolution">
        <div class="section-head">
          <h2>系列演进</h2>
          <div class="switcher">
            <button v-for="f in families" :key="f" @click="family = f" :aria-pressed="family === f">
              {{ f }}
            </button>
          </div>
          <NuxtLink :to="{ path: '/timeline', query: { family } }">完整脉络 <ArrowRight /></NuxtLink>
        </div>
        <div class="journey">
          <NuxtLink v-for="m in releases" :key="m.id" :to="detail(m)">
            <time>{{ displayDate(m) }}</time>
            <div class="thread"><i /></div>
            <h3>{{ m.name }} <ArrowUpRight :size="16" /></h3>
            <p>{{ m.description }}</p>
          </NuxtLink>
        </div>
      </section>
    </div>
  </div>
</template>

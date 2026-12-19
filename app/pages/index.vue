<script setup lang="ts">
import { ArrowRight, Search, CornerDownLeft, ChevronRight, ArrowUpRight } from 'lucide-vue-next'
const world = picks('text')
const dimensions = (Object.keys(metrics) as Metric[]).filter((k) => world.some((m) => m[k] !== null))
const q = ref('')
const input = ref<HTMLInputElement>()
const focused = ref(false)
const domain = ref('text')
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
useSeoMeta({ ogTitle: '灵境 Lingjing · 看见智能的进化' })
useHead({
  script: [
    {
      type: 'application/ld+json',
      textContent: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        name: '灵境 Lingjing',
        url: base,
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
              <button
                @mousedown.prevent
                type="button"
                @click="searchAll"
                class="blue"
              >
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
      <section class="frontier">
        <div class="section-head">
          <h2>前沿模型</h2>
          <div class="switcher">
            <button
              v-for="(label, id) in domains"
              :key="id"
              :aria-pressed="domain === id"
              @click="domain = id"
            >
              {{ label }}
            </button>
          </div>
          <NuxtLink to="/models">全部模型 <ArrowRight /></NuxtLink>
        </div>
        <div class="cards">
          <ModelCard v-for="m in picks(domain)" :key="m.id" :model="m" illustrated />
        </div>
      </section>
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
      <section v-if="dimensions.length" class="capabilities">
        <div class="section-head">
          <h2>能力图谱</h2>
          <NuxtLink to="/rankings">探索评测 <ArrowRight /></NuxtLink>
        </div>
        <div class="matrix scroll">
          <table>
            <thead>
              <tr>
                <th>通用智能</th>
                <th v-for="k in dimensions" :key="k">
                  <NuxtLink :to="'/rankings?metric=' + k">{{ metrics[k] }} ↗</NuxtLink>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in world" :key="m.id">
                <td>
                  <NuxtLink class="flex items-center gap-3" :to="detail(m)"
                    ><Logo :model="m" /> {{ m.name }}</NuxtLink
                  >
                </td>
                <td v-for="k in dimensions" :key="k">
                  <span
                    :style="{ '--shade': m[k] === null ? '0%' : Math.min(100, m[k]! * 0.7) + '%' }"
                    >{{ m[k] ?? '—' }}</span
                  >
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="footnote">
          Artificial Analysis 单项指数，数据来自 OpenRouter（{{
            updated
          }}）。同列颜色越深，得分越高。「—」表示暂无数据。
        </p>
      </section>
      <p class="footnote">
        前沿模型按系列代表性与能力特点选取，排列顺序不代表排名。<NuxtLink class="blue" to="/about"
          >了解收录标准</NuxtLink
        >
      </p>
    </div>
  </div>
</template>

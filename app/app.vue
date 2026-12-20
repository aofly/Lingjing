<script setup lang="ts">
import { Moon, Sun, GitCompareArrows, X, ArrowRight } from 'lucide-vue-next'
const route = useRoute()
const { selection, dark, chosen, toast, compare } = useLibrary()
const nav = [
  ['/', '首页'],
  ['/models', '模型库'],
  ['/industry', '产业'],
  ['/compute', '算力'],
  ['/hardware', '硬件'],
  ['/impact', '应用'],
  ['/timeline', '进化史'],
] as const
const modelNav = [
  ['/models', '模型库'],
  ['/rankings', '能力评测'],
  ['/usage', '模型热度'],
  ['/compare', '模型对比'],
] as const
const inModels = computed(
  () =>
    route.path.startsWith('/model') ||
    modelNav.some(([path]) => route.path.replace(/\/$/, '') === path),
)
const folded = ref(false)
watch(
  () => chosen.value.length,
  () => {
    folded.value = false
  },
)
const base = useRuntimeConfig().public.base
const canonical = computed(() => base + route.path.replace(/(.+)\/$/, '$1'))
useHead({
  titleTemplate: (t) => (t ? t + ' · 灵境 Lingjing' : '灵境 Lingjing · 看见智能的进化'),
  link: [{ rel: 'canonical', href: canonical }],
  htmlAttrs: { class: computed(() => (dark.value ? 'dark' : '')) },
})
useSeoMeta({
  ogUrl: canonical,
  ogLocale: 'zh_CN',
  ogSiteName: '灵境 Lingjing',
  description:
    '全球人工智能发展观测与研究平台。探索模型能力、产业、算力基础设施、芯片供应链与社会应用。',
  ogImage: base + '/globe.webp',
})
onMounted(() => {
  try {
    for (const [key, state] of [['selection', selection]] as const) {
      const value = JSON.parse(localStorage.getItem(key) || '[]')
      if (Array.isArray(value) && !state.value.length)
        state.value = value.filter((id) => byId.has(id))
      watch(
        state,
        (v) => {
          try {
            localStorage.setItem(key, JSON.stringify(v))
          } catch {}
        },
        { deep: true },
      )
    }
    dark.value = localStorage.getItem('theme') === 'dark'
    watch(dark, (v) => {
      try {
        localStorage.setItem('theme', v ? 'dark' : 'light')
      } catch {}
    })
  } catch {}
})
</script>
<template>
  <header>
    <div class="wrap topbar flex items-center">
      <NuxtLink to="/" class="brand flex items-center"
        ><img src="/brand.svg" alt="" />灵境 <span>Lingjing</span></NuxtLink
      >
      <nav class="flex">
        <NuxtLink
          v-for="[path, name] in nav"
          :key="path"
          :to="path"
          :class="{
            current:
              route.path.replace(/(.+)\/$/, '$1') === path || (path === '/models' && inModels),
          }"
          >{{ name }}</NuxtLink
        >
      </nav>
      <div class="actions flex items-center ml-auto">
        <NuxtLink to="/compare" aria-label="模型对比"
          ><GitCompareArrows /><span v-if="chosen.length" class="counter">{{
            chosen.length
          }}</span></NuxtLink
        >
        <i></i>
        <a
          href="https://github.com/aofly/Lingjing"
          target="_blank"
          rel="noopener"
          aria-label="GitHub 仓库"
          ><img class="mono" width="21" height="21" src="/logos/github.svg" alt=""
        /></a>
        <button @click="dark = !dark" :aria-label="dark ? '切换浅色' : '切换深色'">
          <Sun v-if="dark" /><Moon v-else />
        </button>
      </div>
    </div>
  </header>
  <div v-if="inModels" class="subnav">
    <div class="wrap flex gap-6">
      <NuxtLink v-for="[path, title] in modelNav" :to="path" active-class="blue">{{
        title
      }}</NuxtLink>
    </div>
  </div>
  <main><NuxtPage /></main>
  <footer class="wrap flex items-center justify-between gap-4 flex-wrap">
    <span>灵境 Lingjing · 看见智能的进化</span>
    <div class="flex gap-5">
      <NuxtLink to="/about">数据来源与更新</NuxtLink
      ><a href="/models.json" download>Epoch 模型数据</a
      ><a href="https://github.com/aofly/Lingjing">GitHub</a>
    </div>
  </footer>
  <aside
    v-if="chosen.length && !route.path.startsWith('/compare')"
    class="tray flex items-center gap-3"
    :class="{ folded }"
  >
    <button
      class="inline-flex items-center gap-2"
      :aria-expanded="!folded"
      :aria-label="folded ? '展开对比栏' : '收起对比栏'"
      @click="folded = !folded"
    >
      <GitCompareArrows /><b>{{ folded ? chosen.length : '已选 ' + chosen.length + ' / 4' }}</b>
    </button>
    <template v-if="!folded">
      <div class="flex gap-2 tray-icons">
        <button v-for="m in chosen" :key="m.id" :title="'移除 ' + m.name" @click="compare(m.id)">
          <Logo :model="m" />
        </button>
      </div>
      <NuxtLink class="btn primary" to="/compare">去对比 <ArrowRight /></NuxtLink>
      <button aria-label="清空对比" @click="selection = []"><X /></button>
    </template>
  </aside>
  <div v-if="toast" class="toast" role="status">{{ toast }}</div>
</template>

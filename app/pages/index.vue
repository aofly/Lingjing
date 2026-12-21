<script setup lang="ts">
import { ArrowRight, Search, CornerDownLeft, ChevronRight, ArrowUpRight } from 'lucide-vue-next'

import construction from '../../generated/construction.json'
import recent from '../../generated/recent.json'
const events = [
  ...models
    .filter((m) => m.date)
    .slice(0, 4)
    .map((m) => ({ model: m, label: '模型发布 · ' + m.brand, day: m.date })),
  ...recent.map((p) => ({ model: byId.get(p.id)!, label: 'OpenRouter 上架 · UTC', day: p.day })),
].sort((a, b) => b.day.localeCompare(a.day))
const q = ref('')
const input = ref<HTMLInputElement>()
const focused = ref(false)

const active = ref(-1)
const matches = computed(() => models.filter((m) => match(m, q.value.trim())).slice(0, 5))
const expanded = computed(() => !!(focused.value && q.value.trim()))
function searchAll() {
  selectItem()
}
function selectItem() {
  const m = matches.value[active.value]
  navigateTo(m ? detail(m) : { path: '/models', query: { q: q.value.trim() } })
}
function shortcut(e: KeyboardEvent) {
  if (
    e.target instanceof HTMLElement &&
    e.target !== input.value &&
    e.target.closest('input,select,textarea')
  )
    return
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
</script>
<template>
  <div class="discovery">
    <section class="atlas">
      <div class="wrap">
        <div class="headline">
          <div class="eyebrow"><i />See Intelligence Evolve</div>
          <h1>看见智能的<span>进化</span></h1>
          <p>全球人工智能发展观测与研究平台</p>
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
              placeholder="搜索模型、开发者或技术领域…"
              aria-label="搜索模型、开发者或技术领域"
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
          <div class="quick">
            <NuxtLink to="/rankings">能力评测</NuxtLink><NuxtLink to="/usage">模型热度</NuxtLink
            ><NuxtLink to="/compare">模型对比</NuxtLink>
          </div>
        </div>
        <Globe />
      </div>
    </section>
    <div class="wrap">
      <Panorama />
      <Overview />
      <LazyUsage hydrate-on-visible />

      <section class="chapter">
        <div class="section-head">
          <h2>近期发展动态</h2>
          <NuxtLink to="/models">探索模型库 <ArrowRight /></NuxtLink>
        </div>
        <div class="releases">
          <NuxtLink v-for="{ model: m, day, label } in events" :to="detail(m)"
            ><Logo :model="m" />
            <div>
              <strong>{{ m.name }}</strong><small>{{ label }}</small>
            </div>
            <time>{{ day }}</time><ArrowUpRight :size="16"
          /></NuxtLink>
          <NuxtLink
            v-for="site in construction"
            :to="{ path: '/compute', query: { metric: 'centers', entity: site.name } }"
          >
            <div>
              <strong>{{ site.name }}</strong
              ><small>建设节点 · 估算 {{ compact(site.capacity) }} H100e</small>
            </div>
            <time>{{ site.day }}</time><ArrowUpRight :size="16" />
          </NuxtLink>
        </div>
        <p class="credit">
          按模型发布日期、平台上架日与设施建设节点分别选取近期记录。来源为 Epoch AI 与 OpenRouter。
        </p>
      </section>
    </div>
  </div>
</template>

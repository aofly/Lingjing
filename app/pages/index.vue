<script setup lang="ts">
import { ArrowRight, Search, CornerDownLeft, ChevronRight, ArrowUpRight } from 'lucide-vue-next'
const { health, latest, stale } = useStatus()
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
          <p>
            收录 {{ num(models.length) }} 条模型记录，覆盖
            {{ countries.filter((c) => geo[c]).length }} 个国家与地区。
          </p>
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
              placeholder="搜索模型、机构或研究领域…"
              aria-label="搜索模型、机构或研究领域"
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
          <NuxtLink to="/about" class="statusline"
            ><i
              :class="{
                partial: sources.some((k) => stale(health[k]) || health[k].status === 'failed'),
              }" />{{
              sources.some((k) => stale(health[k]))
                ? '检查逾期'
                : sources.some((k) => health[k].status === 'failed')
                  ? '部分同步失败'
                  : sources.filter((k) => health[k].count).length + ' / 5 数据集可用'
            }}
            · 最近同步 {{ displayTime(latest) }} 北京时间 <ChevronRight :size="14"
          /></NuxtLink>
        </div>
        <Globe />
        <NuxtLink class="worldcredit" to="/about"
          >Epoch AI · 模型日期至 {{ manifest.models.span[1] }}</NuxtLink
        >
      </div>
    </section>
    <div class="wrap">
      <Panorama />
      <LazyUsage hydrate-on-visible />
      <LazyTechnology hydrate-on-visible />
      <section class="chapter">
        <div class="section-head">
          <h2>近期模型发布</h2>
          <NuxtLink to="/models">探索模型库 <ArrowRight /></NuxtLink>
        </div>
        <div class="releases">
          <NuxtLink v-for="m in models.slice(0, 6)" :to="detail(m)"
            ><Logo :model="m" />
            <div>
              <strong>{{ m.name }}</strong
              ><small>{{ m.org || '机构未披露' }}</small>
            </div>
            <time>{{ m.date }}</time
            ><ArrowUpRight :size="16"
          /></NuxtLink>
        </div>
        <Credit source="models" />
      </section>
    </div>
  </div>
</template>

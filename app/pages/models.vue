<script setup lang="ts">
import {
  Orbit,
  LayoutGrid,
  Rows3,
  AudioLines,
  Search,
  Image,
  Video,
  MessageSquareText,
  SlidersHorizontal,
  ArrowDownWideNarrow,
  ChevronDown,
  X,
  SearchX,
  Bookmark,
} from 'lucide-vue-next'
const route = useRoute()
const { saved } = useLibrary()
const favorites = computed(() => route.query.saved === '1')
const types = [
  { id: 'all', name: '全部模型', icon: LayoutGrid },
  { id: 'text', name: '语言与多模态', icon: MessageSquareText },
  { id: 'image', name: '图像生成', icon: Image },
  { id: 'video', name: '视频生成', icon: Video },
  { id: 'audio', name: '音频', icon: AudioLines },
  { id: 'science', name: '科学计算', icon: Orbit },
]
const orders = [
  '推荐排序',
  '官方时间最新',
  'AA 智能指数最高',
  '输入价格最低',
  '输出价格最低',
  '上下文最长',
  'ECI 综合能力最高',
]
const abilities = ['不限', '深度推理', '多模态', '工具调用', '结构化输出']
const { value: state } = useState('explorer', () =>
  reactive({
    q: '',
    type: 'all',
    provider: '',
    ability: 0,
    context: 0,
    open: false,
    order: 0,
    list: false,
    count: 18,
  }),
)
const defaults = {
  q: '',
  type: 'all',
  provider: '',
  ability: 0,
  context: 0,
  open: false,
  order: 0,
  count: 18,
}
const brands = [...new Set(models.map((m) => m.brand))].sort()
const brand = useState('model-brand', () => '')
const curated = useState('model-official', () => false)
function reset() {
  brand.value = ''
  curated.value = false
  Object.assign(state, defaults)
}
const refine = ref(false)
const input = ref<HTMLInputElement>()
const filters = computed(
  () =>
    [brand.value, curated.value, state.provider, state.ability, state.open, state.context].filter(
      Boolean,
    ).length,
)
const results = computed(() => {
  const { type, provider, open, q, ability, context } = state
  const matches = recommended.filter(
    (m) =>
      (!brand.value || m.brand === brand.value) &&
      (!curated.value || m.official) &&
      (!favorites.value || saved.value.includes(m.id)) &&
      (type === 'all' || m.domain === type) &&
      (!provider || m.provider === provider) &&
      (m.context ?? 0) >= context &&
      (!open || m.open) &&
      match(m, q) &&
      [true, m.reasoning, m.inputs.length > 1, m.tools, m.structured][ability],
  )
  switch (state.order) {
    case 1:
      return matches.sort((a, b) => (b.released ?? '').localeCompare(a.released ?? ''))
    case 2:
      return matches.sort((a, b) => (b.score ?? -1) - (a.score ?? -1))
    case 3:
      return matches.sort((a, b) => (a.input ?? Infinity) - (b.input ?? Infinity))
    case 4:
      return matches.sort((a, b) => (a.output ?? Infinity) - (b.output ?? Infinity))
    case 5:
      return matches.sort((a, b) => (b.context ?? 0) - (a.context ?? 0))
    case 6:
      return matches.sort(
        (a, b) => (epochById.get(b.id)?.eci ?? -1) - (epochById.get(a.id)?.eci ?? -1),
      )
    default:
      return matches
  }
})
watch(results, () => {
  state.count = 18
})
watch(favorites, () => {
  reset()
  refine.value = false
})
function shortcut(e: KeyboardEvent) {
  if (e.key === '/' && document.activeElement !== input.value) {
    e.preventDefault()
    input.value?.focus()
  }
  if (e.key === 'Escape') {
    refine.value = false
    input.value?.blur()
  }
}
onMounted(() => window.addEventListener('keydown', shortcut))
onBeforeUnmount(() => window.removeEventListener('keydown', shortcut))

watch(
  () => route.query,
  ({ q, brand: key }) => {
    if (typeof key === 'string' && brands.includes(key)) {
      reset()
      brand.value = key
    } else if (typeof q === 'string') {
      reset()
      state.q = q
    }
  },
  { immediate: true },
)
useSeoMeta({ title: '全球 AI 模型库' })
</script>
<template>
  <div class="wrap">
    <div v-if="favorites" class="intro">
      <h1 class="flex items-center gap-3"><Bookmark class="blue" />我的收藏</h1>
      <p>已收藏 {{ saved.length }} 个模型，保存在当前浏览器中。</p>
    </div>
    <div v-else class="intro">
      <h1>模型库</h1>
      <p>
        共 {{ models.length }} 个条目，含 {{ profiles.length }} 份官方资料档案，{{
          epochData.length
        }}
        款模型可在 <NuxtLink class="blue" to="/?scope=all#panorama">全景图</NuxtLink> 中查看评测。
      </p>
    </div>
    <div class="flex items-center justify-between tabbar">
      <div class="flex types">
        <button
          v-for="t in types"
          :key="t.id"
          @click="state.type = t.id"
          :aria-pressed="state.type === t.id"
          :class="{ current: state.type === t.id }"
        >
          <component :is="t.icon" />{{ t.name }}
        </button>
      </div>
      <NuxtLink to="/about" class="update"
        ><i />数据更新于 {{ updated.replaceAll('-', '.') }}</NuxtLink
      >
    </div>
    <div class="tools flex items-center">
      <label class="search flex items-center">
        <Search /><input
          v-model.trim="state.q"
          ref="input"
          placeholder="搜索模型、品牌、系列或开发者"
          type="search"
          aria-label="搜索模型"
        />
        <kbd v-if="!state.q">/</kbd>
      </label>
      <button
        class="btn"
        :class="{ active: refine || filters }"
        @click="refine = !refine"
        :aria-expanded="refine"
      >
        <SlidersHorizontal />筛选{{ filters ? ' · ' + filters : ''
        }}<ChevronDown :class="{ flipped: refine }" class="down" />
      </button>
      <label class="btn sorter"
        ><ArrowDownWideNarrow />{{ orders[state.order] }}<ChevronDown class="down" />
        <select v-model="state.order" aria-label="排序">
          <option v-for="(order, i) in orders" :key="order" :value="i">{{ order }}</option>
        </select>
      </label>
      <div class="views flex">
        <button aria-label="卡片视图" :aria-pressed="!state.list" @click="state.list = false">
          <LayoutGrid />
        </button>
        <button aria-label="列表视图" :aria-pressed="state.list" @click="state.list = true">
          <Rows3 />
        </button>
      </div>
    </div>
    <div v-if="refine" class="panel refine flex items-center gap-4 flex-wrap">
      <label
        >品牌<select v-model="brand">
          <option value="">全部品牌</option>
          <option v-for="b in brands" :key="b">{{ b }}</option>
        </select></label
      >
      <label
        >开发者<select v-model="state.provider">
          <option value="">全部开发者</option>
          <option v-for="p in providers" :key="p">{{ p }}</option>
        </select></label
      >
      <label
        >能力<select v-model="state.ability">
          <option v-for="(a, i) in abilities" :value="i" :key="a">{{ a }}</option>
        </select></label
      >
      <label
        >上下文<select v-model="state.context">
          <option :value="0">不限</option>
          <option v-for="n in [32000, 128000, 256000, 1000000]" :value="n" :key="n">
            ≥ {{ contextSize(n) }}
          </option>
        </select></label
      >
      <label><input type="checkbox" v-model="curated" /> 仅官方资料档案</label>
      <label><input type="checkbox" v-model="state.open" /> 仅开放权重</label>
      <button class="blue ml-auto" @click="reset">重置全部</button>
    </div>
    <div
      v-if="state.q || filters || state.type !== 'all'"
      class="flex flex-wrap items-center gap-4 mb-4 muted"
    >
      <button v-if="brand" class="btn active" @click="brand = ''">{{ brand }} <X /></button>
      找到 {{ results.length }} 个模型<button
        class="blue inline-flex gap-1 items-center"
        @click="reset"
      >
        <X :size="14" />清除条件
      </button>
    </div>
    <div class="cards" :class="{ rows: state.list }">
      <ModelCard v-for="m in results.slice(0, state.count)" :key="m.id" :model="m" />
    </div>
    <div class="empty" v-if="!results.length">
      <SearchX />
      <h2>{{ favorites && !saved.length ? '还没有收藏的模型' : '没有符合条件的模型' }}</h2>
      <NuxtLink v-if="favorites && !saved.length" class="btn" to="/models">探索模型库</NuxtLink
      ><button v-else class="btn" @click="reset">清除搜索与筛选</button>
    </div>
    <div class="text-center mt-8" v-if="results.length > state.count">
      <button class="btn" @click="state.count += 18">
        加载更多 · {{ state.count }} / {{ results.length }}<ChevronDown />
      </button>
    </div>
    <p class="footnote">
      官方时间取自原始资料。评测日期、平台上架时间与官方事件分开记录。<NuxtLink
        class="blue"
        to="/about"
        >数据说明</NuxtLink
      >
    </p>
  </div>
</template>

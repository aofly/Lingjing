<script setup lang="ts">
import { ArrowUpRight, ArrowDownUp } from 'lucide-vue-next'
useSeoMeta({
  title: '全球 AI 模型进化史',
  description: '按厂商公告、论文和更新日志回看 AI 模型的能力变迁，浏览各系列发布、预览和重要更新。',
})
const route = useRoute()
const family = ref('')
const year = ref('')
const domain = ref('')
const ascending = ref(false)
const events = profiles.filter((m) => m.released)
const panorama = computed(() => ({
  path: '/',
  query: {
    y: 'domain',
    field: domain.value || undefined,
    scope: family.value ? 'custom' : 'all',
    select: family.value ? 's:' + family.value : undefined,
    start: year.value ? year.value + '-01-01' : undefined,
    end: year.value ? year.value + '-12-31' : undefined,
  },
  hash: '#panorama',
}))
const entries = computed(() =>
  events.filter(
    (m) =>
      (!domain.value || m.domain === domain.value) && (!family.value || m.family === family.value),
  ),
)
const families = computed(() =>
  [
    ...new Set(
      events.filter((m) => !domain.value || m.domain === domain.value).map((m) => m.family!),
    ),
  ].sort(),
)
const years = [...new Set(events.map((m) => m.released!.slice(0, 4)))].sort()
const groups = computed(() =>
  years.map((y) => ({ year: y, items: entries.value.filter((m) => m.released!.startsWith(y)) })),
)
function selectYear(value: string) {
  if (groups.value.some((g) => g.year === value && g.items.length))
    year.value = year.value === value ? '' : value
}
const counts = computed(() => groups.value.map((g) => g.items.length))
const visible = computed(() => {
  const list = groups.value.filter((g) => g.items.length && (!year.value || year.value === g.year))
  return ascending.value
    ? list.map((g) => ({ ...g, items: [...g.items].reverse() }))
    : list.reverse()
})
watch(
  () => route.query,
  ({ family: k, field, year: selected }) => {
    domain.value = typeof field === 'string' && Object.hasOwn(domains, field) ? field : ''
    family.value = typeof k === 'string' && families.value.includes(k) ? k : ''
    year.value = ''
    if (typeof selected === 'string') selectYear(selected)
  },
  { immediate: true },
)
watch(
  domain,
  () => {
    family.value = ''
  },
  { flush: 'sync' },
)
watch(
  [family, domain],
  () => {
    year.value = ''
  },
  { flush: 'sync' },
)
</script>
<template>
  <div class="wrap">
    <div class="intro chronicle-intro">
      <h1>模型进化史</h1>
      <p>
        从官方公告、技术报告和更新日志回看
        {{ events.length }} 个关键节点。时间按资料公布日记录。<NuxtLink class="blue" :to="panorama"
          >在全景图回放 →</NuxtLink
        >
      </p>
    </div>
    <div class="panel pad chronology">
      <div class="flex gap-3 flex-wrap items-center picker">
        <select v-model="domain" aria-label="领域">
          <option value="">全部领域</option>
          <option v-for="(name, key) in domains" :key="key" :value="key">{{ name }}</option>
        </select>
        <select v-model="family" aria-label="系列">
          <option value="">全部系列</option>
          <option v-for="f in families" :key="f">{{ f }}</option>
        </select>
        <select v-model="year" aria-label="年份">
          <option value="">全部年份</option>
          <option v-for="g in groups.filter((x) => x.items.length)" :key="g.year">
            {{ g.year }}
          </option>
        </select>
        <button class="btn ml-auto" @click="ascending = !ascending">
          <ArrowDownUp />{{ ascending ? '最早在前' : '最新在前' }}
        </button>
      </div>
      <HistoryChart :years="years" :counts="counts" :year="year" @select="selectYear" />
      <p class="muted text-sm">柱形表示灵境收录的年度节点数量，点击可筛选。数据仅覆盖精选记录。</p>
    </div>
    <div class="history" v-for="group in visible" :key="group.year">
      <h2>
        {{ group.year }} <small class="muted font-normal">· {{ group.items.length }} 项</small>
      </h2>
      <div class="milestones">
        <div class="moment" v-for="m in group.items" :key="m.id">
          <time :datetime="m.released!">{{ m.released!.slice(5).replace('-', '.') }}</time>
          <Logo :model="m" />
          <div>
            <NuxtLink class="milestone-name" :to="detail(m)">{{ m.name }}</NuxtLink>
            <span class="badge">{{ m.event }}</span>
            <p>{{ m.description }}</p>
            <a
              class="muted inline-flex items-center gap-1"
              :href="m.official!"
              rel="noopener"
              target="_blank"
              >{{ m.provider }} <ArrowUpRight :size="14"
            /></a>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

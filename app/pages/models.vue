<script setup lang="ts">
import { ChevronLeft, ChevronRight, Search } from 'lucide-vue-next'
useHead({ title: '模型库' })
const route = useRoute()
const q = ref(''),
  domain = ref(''),
  org = ref(''),
  country = ref(''),
  weight = ref(''),
  from = ref(''),
  to = ref(''),
  order = ref('new')
const page = ref(1),
  search = ref<HTMLInputElement>()
function apply(params: Record<string, unknown>) {
  for (const [name, field] of Object.entries({ q, domain, org, country, weight, from, to }))
    field.value = String(params[name] || '')
}
onMounted(() => {
  apply(route.query)
  window.addEventListener('keydown', shortcut)
})
watch(() => route.query, apply)
onBeforeUnmount(() => window.removeEventListener('keydown', shortcut))
function shortcut(e: KeyboardEvent) {
  if (e.key === '/' && e.target !== search.value) {
    e.preventDefault()
    search.value?.focus()
  }
}
const list = computed(() => {
  const rows = models.filter(
    (m) =>
      (!q.value || match(m, q.value)) &&
      (!domain.value || splitList(m.domain).includes(domain.value)) &&
      (!org.value ||
        splitList(m.org).some((o) => o.toLowerCase().includes(org.value.toLowerCase()))) &&
      (!country.value || splitList(m.country).includes(country.value)) &&
      (!weight.value || (m.weight || 'unknown') === weight.value) &&
      (!from.value || m.date >= from.value) &&
      (!to.value || (m.date && m.date <= to.value)),
  )
  if (order.value === 'old') rows.sort((a, b) => (a.date || 'z').localeCompare(b.date || 'z'))
  if (order.value === 'name') rows.sort((a, b) => a.name.localeCompare(b.name))
  return rows
})
watch(list, () => (page.value = 1))
const pages = computed(() => Math.ceil(list.value.length / 40))
function move(n: number) {
  page.value += n
  window.scrollTo(0, 0)
}
function clearFilters() {
  apply({})
  order.value = 'new'
}
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <div class="eyebrow"><i />Model library</div>
      <h1>
        模型库 <small>{{ num(list.length) }}</small>
      </h1>
      <p>
        技术档案来自 Epoch AI，另收录 Arena 与 OpenRouter
        等来源确认的版本。未披露发布日期的条目排在末尾。
      </p>
    </div>
    <div class="controls filters">
      <label class="query"
        ><Search :size="17" /><input
          type="search"
          ref="search"
          v-model="q"
          aria-label="搜索模型"
          placeholder="搜索模型、开发者或领域…"
      /></label>
      <select v-model="domain" aria-label="领域">
        <option value="">全部领域</option>
        <option v-for="d in categories" :value="d">{{ labels[d] || d }}</option>
      </select>
      <input
        type="search"
        aria-label="开发者"
        list="developers"
        v-model="org"
        placeholder="全部开发者"
      />
      <datalist id="developers"><option v-for="o in organizations" :value="o" /></datalist>
      <select v-model="country" aria-label="地区筛选">
        <option value="">全部国家与地区</option>
        <option v-for="c in countries" :value="c">{{ region(c) }}</option>
      </select>
      <select v-model="weight" aria-label="权重筛选">
        <option value="">全部</option>
        <option value="Yes">开放权重</option>
        <option value="No">未开放权重</option>
        <option value="unknown">未披露</option>
      </select>
      <input type="date" v-model="from" aria-label="发布起始" /> 至
      <input type="date" v-model="to" aria-label="发布截止" />
      <select v-model="order" aria-label="排序">
        <option value="new">最新发布</option>
        <option value="old">最早发布</option>
        <option value="name">名称 A–Z</option>
      </select>
      <button @click="clearFilters" class="bare">清除筛选</button>
    </div>
    <div class="scroll library" v-if="list.length">
      <table>
        <thead>
          <tr>
            <th>模型</th>
            <th>开发者</th>
            <th>国家与地区</th>
            <th>领域</th>
            <th>权重</th>
            <th>发布日期</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in list.slice((page - 1) * 40, page * 40)" :key="m.id">
            <td>
              <NuxtLink :to="detail(m)" class="flex items-center gap-3"
                ><Logo :model="m" /><b>{{ m.name }}</b></NuxtLink
              >
            </td>
            <td :title="m.org">
              {{ splitList(m.org).slice(0, 2).join(' · ') || '—'
              }}{{ splitList(m.org).length > 2 ? ' 等' : '' }}
            </td>
            <td>{{ splitList(m.country).map(region).join(' · ') || '—' }}</td>
            <td>
              {{
                splitList(m.domain)
                  .map((d) => labels[d] || d)
                  .join(' · ') || '—'
              }}
            </td>
            <td>{{ weightName(m.weight) }}</td>
            <td>
              <time>{{ m.date || '—' }}</time>
            </td>
            <td><ModelButtons :id="m.id" /></td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-else class="empty">
      暂无匹配模型 <NuxtLink class="blue" to="/models" @click="apply({})">浏览全部模型</NuxtLink>
    </div>
    <div v-if="pages > 1" class="pager">
      <button class="btn" :disabled="page === 1" @click="move(-1)"><ChevronLeft />上一页</button
      >{{ page }} / {{ pages
      }}<button class="btn" :disabled="page >= pages" @click="move(1)">
        下一页<ChevronRight />
      </button>
    </div>
  </div>
</template>

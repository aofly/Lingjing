<script setup lang="ts">
import { X, Plus, Link2, Search, Check, GitCompareArrows } from 'lucide-vue-next'
useSeoMeta({ title: '模型能力与评测对比' })
const route = useRoute()
const { chosen, selection, compare, notify } = useLibrary()
const dialog = ref<HTMLDialogElement>()
const search = ref('')
const differences = ref(false)
const sharedOnly = ref(false)
const common = computed(() =>
  indicatorKeys.filter((k) =>
    chosen.value.every((m) => reading(epochById.get(m.id), k) !== undefined),
  ),
)
const axis = ref<Indicator>('eci')
watch(common, (keys) => {
  if (!keys.includes(axis.value)) axis.value = 'eci'
})
const choices = computed(() => recommended.filter((m) => match(m, search.value)))
const rows = computed(() => {
  const list: [string, (m: Model) => string][] = [
    ['开发者', (m) => m.provider],
    ['品牌', (m) => m.brand],
    ['系列', (m) => m.family || '—'],
    ['产品线', (m) => (m.series !== m.family ? m.series || '—' : '—')],
    ['领域', (m) => domains[m.domain] ?? '—'],
    ['能力特点', (m) => m.tags.join(' · ') || features(m).join(' · ') || '—'],
    ['官方时间', (m) => (m.released ? m.released + ' ' + m.event : '—')],
    ['输入类型', (m) => modes(m.inputs)],
    ['输出类型', (m) => modes(m.outputs)],
    ['权重', weightStatus],
  ]
  for (const key of indicatorKeys)
    list.push(['Epoch · ' + indicators[key][0], (m) => metricText(epochById.get(m.id), key)])
  for (const key of Object.keys(metrics) as Metric[])
    list.push(['AA · ' + metrics[key], (m) => m[key]?.toString() ?? '—'])
  list.push(
    ['上下文窗口', (m) => m.context?.toLocaleString('en-US') ?? '—'],
    ['最大输出', (m) => m.limit?.toLocaleString('en-US') ?? '—'],
    ['平台上架', (m) => m.listed || '—'],
  )
  return list
    .filter(
      ([label]) => !sharedOnly.value || chosen.value.length < 2 || /^(Epoch|AA) ·/.test(label),
    )
    .map(([label, get]) => ({ label, values: chosen.value.map(get) }))
    .filter(
      (row) =>
        (!sharedOnly.value || chosen.value.length < 2 || !row.values.includes('—')) &&
        row.values.some((v) => v !== '—') &&
        (!differences.value || chosen.value.length < 2 || new Set(row.values).size > 1),
    )
})
function pick() {
  search.value = ''
  dialog.value?.showModal()
}
const shareLink = ref('')
async function share() {
  const url = new URL('/compare', location.origin)
  url.searchParams.set('models', selection.value.join(','))
  try {
    await navigator.clipboard.writeText(url.href)
    notify('已复制对比链接')
  } catch {
    shareLink.value = url.href
  }
}
watch(
  selection,
  () => {
    shareLink.value = ''
  },
  { deep: true },
)
watch(
  () => route.query.models,
  (raw) => {
    const ids = [...new Set(String(raw || '').split(','))].filter((id) => byId.has(id)).slice(0, 4)
    if (ids.length) selection.value = ids
  },
  { immediate: true },
)
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <h1>模型对比</h1>
      <p>最多同时对比 4 个模型，比较各自擅长的任务、发布时间和评测表现。</p>
    </div>
    <div class="compare-tools flex items-center flex-wrap gap-4 mb-5">
      <button v-if="chosen.length < 4" class="btn primary" @click="pick"><Plus />添加模型</button>
      <button v-if="chosen.length" class="btn" @click="share"><Link2 />分享对比</button>
      <div
        v-if="chosen.length && (common.length || chosen.every((m) => m.released))"
        class="flex items-center picker gap-1"
      >
        <select v-if="common.length > 1" aria-label="全景共同指标" v-model="axis">
          <option v-for="k in common" :key="k" :value="k">{{ indicators[k][0] }}</option>
        </select>
        <NuxtLink
          class="btn"
          :to="{
            path: '/',
            query: {
              scope: 'custom',
              y: common.length ? axis : 'domain',
              select: chosen.map((m) => 'm:' + m.id).join(','),
            },
            hash: '#panorama',
          }"
          >{{ common.length ? '在全景图观察' : '对照官方事件' }}</NuxtLink
        >
      </div>
      <label v-if="chosen.length > 1" class="flex items-center gap-2"
        ><input v-model="differences" type="checkbox" />只看差异</label
      >
      <label v-if="chosen.length > 1" class="flex items-center gap-2">
        <input v-model="sharedOnly" type="checkbox" />仅共同评测
      </label>
      <button v-if="chosen.length" class="muted ml-auto" @click="selection = []">清空</button>
    </div>
    <input
      v-if="shareLink"
      readonly
      class="field mb-5"
      :value="shareLink"
      @focus="($event.target as HTMLInputElement).select()"
    />
    <div v-if="chosen.length" class="stack">
      <section class="panel scroll">
        <table :class="{ pair: chosen.length === 2 }">
          <thead>
            <tr>
              <th>对比项</th>
              <th v-for="m in chosen" :key="m.id">
                <div class="flex justify-between items-center mb-3">
                  <Logo :model="m" /><button :aria-label="'移除 ' + m.name" @click="compare(m.id)">
                    <X />
                  </button>
                </div>
                <NuxtLink :to="detail(m)">{{ m.name }}</NuxtLink>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!rows.length">
              <td :colspan="chosen.length + 1">
                {{
                  differences ? '当前条件下没有可显示的差异' : '没有所有所选模型都参加的同项评测'
                }}
              </td>
            </tr>
            <tr v-for="row in rows" :key="row.label">
              <td>{{ row.label }}</td>
              <td v-for="(v, i) in row.values" :key="i">{{ v }}</td>
            </tr>
          </tbody>
        </table>
      </section>
      <details class="panel pad secondary" v-if="chosen.some((m) => m.listed)">
        <summary>参考费用与用量估算</summary>
        <div
          v-for="m in chosen.filter((m) => m.listed)"
          :key="m.id"
          class="cost flex flex-wrap items-center justify-between"
        >
          <strong>{{ m.name }}</strong>
          <span v-if="m.input !== null"
            >每百万 Token · 输入 {{ money(m.input) }} / 输出 {{ money(m.output) }}</span
          >
          <span v-else>每次请求 {{ money(m.request) }}</span>
        </div>
        <Costs
          v-if="chosen.some((m) => m.input !== null)"
          class="mt-4"
          :items="chosen.filter((m) => m.input !== null)"
        />
      </details>
      <p class="muted">
        上下文和最大输出以 Token 计。Epoch 单项为原始均分，ECI 和 Artificial
        Analysis（AA）分别使用独立指数。仅横向比较同一行，受测配置详见模型页。缺失值以「—」表示。<NuxtLink
          class="blue"
          to="/about"
          >数据说明</NuxtLink
        >
      </p>
    </div>
    <div v-else class="empty panel">
      <GitCompareArrows class="blue" />
      <h2>选择模型开始对比</h2>
      <button class="btn" @click="selection = recommended.slice(0, 3).map((m) => m.id)">
        试试比较前三个推荐模型
      </button>
    </div>
    <dialog ref="dialog" class="panel pad" aria-label="添加模型">
      <div class="flex justify-between items-center mb-5">
        <h2>添加模型 · {{ chosen.length }} / 4</h2>
        <button aria-label="关闭" @click="dialog?.close()"><X /></button>
      </div>
      <label class="search flex items-center"
        ><Search /><input v-model="search" autofocus placeholder="搜索模型、开发者"
      /></label>
      <div class="choices">
        <button
          v-for="m in choices"
          :key="m.id"
          @click="compare(m.id)"
          :class="{ blue: selection.includes(m.id) }"
        >
          <Logo :model="m" />{{ m.name
          }}<Check v-if="selection.includes(m.id)" class="ml-auto" /><Plus v-else class="ml-auto" />
        </button>
        <p v-if="!choices.length" class="mt-5 muted">没有匹配的模型</p>
      </div>
      <button class="btn primary w-full mt-4" @click="dialog?.close()">完成</button>
    </dialog>
  </div>
</template>

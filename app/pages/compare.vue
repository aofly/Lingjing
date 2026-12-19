<script setup lang="ts">
import { X, Plus, Link2, Search, Check, GitCompareArrows } from 'lucide-vue-next'
useSeoMeta({ title: '模型对比与成本估算' })
const route = useRoute()
const { chosen, selection, compare, notify } = useLibrary()
const dialog = ref<HTMLDialogElement>()
const search = ref('')
const differences = ref(false)
const choices = computed(() => recommended.filter((m) => match(m, search.value)))
const rows = computed(() => {
  const list: [string, (m: Model) => string][] = [
    ['开发者', (m) => m.provider],
    ['平台上架', (m) => m.date],
    ['输入类型', (m) => modes(m.inputs)],
    ['输出类型', (m) => modes(m.outputs)],
    ['上下文窗口', (m) => m.context.toLocaleString('en-US')],
    ['最大输出', (m) => m.limit?.toLocaleString('en-US') ?? '—'],
    ['输入 / 1M', (m) => money(m.input)],
    ['输出 / 1M', (m) => money(m.output)],
    ['每次请求', (m) => money(m.request)],
    ['开放权重', (m) => (m.open ? '是' : '否')],
    ['深度推理', (m) => (m.reasoning ? '支持' : '未标注')],
    ['工具调用', (m) => (m.tools ? '支持' : '未标注')],
    ['结构化输出', (m) => (m.structured ? '支持' : '未标注')],
  ]
  for (const key of Object.keys(metrics) as Metric[])
    list.push([metrics[key], (m) => m[key]?.toString() ?? '—'])
  return list
    .map(([label, get]) => ({ label, values: chosen.value.map(get) }))
    .filter(
      (row) =>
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
      <p>最多同时对比 4 个模型，查看能力、规格与相同用量下的费用。</p>
    </div>
    <div class="flex items-center flex-wrap gap-4 mb-5">
      <button v-if="chosen.length < 4" class="btn primary" @click="pick"><Plus />添加模型</button>
      <button v-if="chosen.length" class="btn" @click="share"><Link2 />分享对比</button>
      <label v-if="chosen.length > 1" class="flex items-center gap-2"
        ><input v-model="differences" type="checkbox" />只看差异</label
      >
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
        <table>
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
            <tr v-for="row in rows" :key="row.label">
              <td>{{ row.label }}</td>
              <td v-for="(v, i) in row.values" :key="i">{{ v }}</td>
            </tr>
          </tbody>
        </table>
      </section>
      <Costs :items="chosen" />
      <p class="muted">
        上下文和最大输出以 Token 计。评测为 Artificial Analysis 指数，缺失值以「—」表示。<NuxtLink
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
          <Logo :model="m" />{{ m.name }}<Check v-if="selection.includes(m.id)" class="ml-auto" /><Plus
            v-else
            class="ml-auto"
          />
        </button>
        <p v-if="!choices.length" class="mt-5 muted">没有匹配的模型</p>
      </div>
      <button class="btn primary w-full mt-4" @click="dialog?.close()">完成</button>
    </dialog>
  </div>
</template>

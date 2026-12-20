<script setup lang="ts">
import { X, Link2 } from 'lucide-vue-next'
useHead({ title: '模型对比' })
const route = useRoute(),
  { chosen, selection, compare, notify } = useLibrary()
const q = ref(''),
  diff = ref(false),
  profiles = shallowRef<Record<string, Profile>>({})
const matches = computed(() =>
  models
    .filter((m) => !selection.value.includes(m.id) && (!q.value || match(m, q.value)))
    .slice(0, 10),
)
const rows = computed(() => {
  const list: [string, (m: Model) => string][] = [
    ['开发机构', (m) => m.org],
    ['发布日', (m) => m.date],
    ['国家与地区', (m) => splitList(m.country).map(region).join(' / ')],
    [
      '领域',
      (m) =>
        splitList(m.domain)
          .map((d) => labels[d] || d)
          .join(' · '),
    ],
    ['开放状态', (m) => weightName(m.weight)],
  ]
  for (const [k, label] of Object.entries(profileFields).slice(0, 17))
    list.push([label, (m) => profiles.value[m.id]?.[k] || ''])
  return list
    .map(([title, fn]) => ({ title, values: chosen.value.map(fn) }))
    .filter((r) => r.values.some(Boolean) && (!diff.value || new Set(r.values).size > 1))
})
async function share() {
  const url = location.origin + '/compare?ids=' + selection.value.join(',')
  try {
    await navigator.clipboard.writeText(url)
    notify('对比链接已复制')
  } catch {
    window.prompt('复制链接', url)
  }
}
onMounted(() => {
  if (route.query.ids)
    selection.value = distinct(String(route.query.ids).split(','))
      .filter((id) => byId.has(id))
      .slice(0, 4)
  watch(
    chosen,
    async (value) => {
      await Promise.all(
        value.map(async (m) => {
          if (profiles.value[m.id]) return
          try {
            const p = await getProfile(m.id)
            profiles.value = { ...profiles.value, [m.id]: p }
          } catch {
            notify('档案读取失败')
          }
        }),
      )
    },
    { immediate: true },
  )
})
function pick(id:string){compare(id);q.value=''}
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <div class="eyebrow"><i />Compare</div>
      <h1>模型对比</h1>
      <p>选择最多四个模型。缺失值以横线表示，评测按各自口径展示。</p>
    </div>
    <div class="controls">
      <input
        type="search"
        aria-label="查找对比模型"
        v-model="q"
        placeholder="输入名称添加模型…"
        :disabled="chosen.length >= 4"
      />
      <label><input type="checkbox" v-model="diff" /> 仅看规格差异</label>
      <button class="btn" v-if="chosen.length" @click="share"><Link2 />分享对比</button>
      <button class="bare" v-if="chosen.length" @click="selection = []">清空</button>
    </div>
    <div class="legend" v-if="chosen.length < 4">
      <button
        class="chip"
        v-for="m in matches"
        @click="pick(m.id)"
      >
        ＋ {{ m.name }}</button
      ><span v-if="!matches.length">未找到模型</span>
    </div>
    <template v-if="chosen.length">
      <div class="scroll">
        <table class="pair">
          <thead>
            <tr>
              <th>基础与技术规格</th>
              <th v-for="m in chosen">
                <div class="flex gap-2 items-center">
                  <Logo :model="m" /><NuxtLink :to="detail(m)">{{ m.name }}</NuxtLink
                  ><button aria-label="移除" @click="compare(m.id)"><X /></button>
                </div>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows">
              <td>{{ r.title }}</td>
              <td v-for="v in r.values">{{ v || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <Credit source="models" />
      <p class="hint">
        训练计算成本以 2023 年美元计。Epoch 此表未提供 API
        价格。训练数据规模需结合各模型档案中的单位与说明阅读。
      </p>
      <Observations :items="chosen"
    /></template>
    <div v-else class="empty"><NuxtLink class="blue" to="/models">从模型库选择 →</NuxtLink></div>
  </div>
</template>

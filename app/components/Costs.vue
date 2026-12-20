<script setup lang="ts">
import { Calculator } from 'lucide-vue-next'
defineProps<{ items: Model[] }>()
const prompt = ref(1000000)
const reply = ref(250000)
const valid = computed(() => [prompt.value, reply.value].every((n) => Number.isSafeInteger(n) && n >= 0))
function cost(m: Model) {
  if (m.input == null || m.output == null) return '按请求计费'
  if (!valid.value) return '—'
  const usd = (m.input * prompt.value + m.output * reply.value) / 1e6
  return usd > 0 && usd < 0.0001
    ? '< $0.0001'
    : '$' + usd.toLocaleString('en-US', { maximumFractionDigits: 4, minimumFractionDigits: 2 })
}
</script>
<template>
  <section class="panel pad">
    <h2 class="flex gap-2 items-center mb-5"><Calculator class="blue" :size="21" />文本费用估算</h2>
    <div class="cols">
      <label>累计输入 Token<input class="field" v-model.number="prompt" min="0" type="number" /></label>
      <label>累计输出 Token<input class="field" v-model.number="reply" min="0" type="number" /></label>
    </div>
    <p class="mt-3" v-if="!valid" role="alert">请输入非负整数。</p>
    <div v-for="m in items" :key="m.id" class="cost flex items-center gap-3">
      <Logo :model="m" />{{ m.name }}<b class="blue ml-auto whitespace-nowrap">{{ cost(m) }}</b>
    </div>
    <p class="muted text-sm mt-3">
      按美元基准单价估算多次调用总额，未计入缓存、长上下文分档、时段差异、工具及媒体费用。
    </p>
  </section>
</template>

<script setup lang="ts">
definePageMeta({
  key: (r) => r.fullPath,
  validate: (r) => ['industry', 'compute', 'hardware', 'impact'].includes(String(r.params.area)),
})
const route = useRoute()
const area = route.params.area as Area
const field = fields[area]
useHead({ title: field.title + '研究' })
const q = ref<Record<string, string>>()
onMounted(() => (q.value = route.query as Record<string, string>))
</script>
<template>
  <div class="wrap">
    <div class="intro">
      <div class="eyebrow"><i />{{ field.en }} / {{ field.title }}研究</div>
      <h1>{{ field.question }}</h1>
      <p>{{ field.subtitle }}</p>
    </div>
    <Study v-if="q" :area="area" :initial="q.metric" :entity="q.entity" :country="q.q" />
    <div v-if="area === 'compute'" class="timeworld atlas">
      <div class="intro">
        <h2>全球算力版图</h2>
        <p>
          按所在地查看追踪设施。节点代表国家与地区，选中地区可查看有参考坐标的 GPU
          集群。未确认位置的记录保留在目录中。
        </p>
      </div>
      <Globe initial="centers" />
    </div>
    <div class="notice" v-if="area === 'impact'">
      <NuxtLink class="blue" to="/usage">OpenRouter 模型热度 →</NuxtLink>
      <p>
        另见
        <a href="https://epoch.ai/data/chatgpt-usage" class="blue"
          >Epoch AI / YouGov 的 ChatGPT 使用研究 ↗</a
        >，覆盖 5,000 名分享聊天记录的美国受访者。此处仅链接原研究。
      </p>
    </div>
    <Overview />
  </div>
</template>

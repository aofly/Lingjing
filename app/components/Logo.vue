<script setup lang="ts">
const props = defineProps<{ model: Model }>()
const icons: Record<string, string> = {
  stability: 'stability',
  'z-ai': 'zai',
  'x-ai': 'grok',
  'meta-llama': 'meta',
  anthropic: 'claude',
  moonshotai: 'kimi',
  google: 'google',
  mistralai: 'mistral',
  amazon: 'nova',
  inclusionai: 'ling',
  tencent: 'hunyuan',
  xiaomi: 'xiaomimimo',
  'ibm-granite': 'ibm',
  'bytedance-seed': 'bytedance',
  rekaai: 'reka',
  cognitivecomputations: 'venice',
}
const available =
  'google dalle alibaba deepmind bfl stability baidu bytedance claude cohere deepseek fireworks gemini gemma github grok hunyuan ibm kimi ling liquid meta microsoft minimax mistral morph nousresearch nova nvidia openai perplexity qwen reka relace sakana stepfun upstage venice xiaomimimo zai'.split(
    ' ',
  )
const icon = computed(() => {
  const epochIcon = epochById.get(props.model.id)?.icon
  if (epochIcon) return epochIcon
  if (props.model.brand === 'Meta') return 'meta'
  if (props.model.id === 'openai/dall-e') return 'dalle'
  if (props.model.id.startsWith('google/gemini')) return 'gemini'
  const provider = props.model.id.split('/')[0]!
  const name = props.model.id.includes('/gemma') ? 'gemma' : icons[provider] || provider
  return available.includes(name) ? name : null
})
</script>
<template>
  <img
    v-if="icon"
    class="logo"
    :class="{
      mono: ['openai', 'grok', 'zai', 'xiaomimimo', 'liquid', 'kimi', 'bfl'].includes(icon),
    }"
    :src="'/logos/' + icon + '.svg'"
    alt=""
  />
  <span v-else class="logo initial">{{
    (epochById.get(model.id)?.brand || model.provider)[0]
  }}</span>
</template>

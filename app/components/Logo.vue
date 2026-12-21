<script setup lang="ts">
const props = defineProps<{ model: { brand: string; name: string } }>()
const icons: Record<string, string> = {
  stability: 'stability',
  'z-ai': 'zai',
  'x-ai': 'grok',
  'meta-llama': 'meta',
  anthropic: 'anthropic',
  moonshotai: 'kimi',
  google: 'google',
  mistralai: 'mistral',

  inclusionai: 'ling',
  tencent: 'tencent-color',
  xiaomi: 'xiaomimimo',
  'ibm-granite': 'ibm',
  'bytedance-seed': 'bytedance',
  rekaai: 'reka',
  cognitivecomputations: 'venice',
}
const available =
  'anthropic xai moonshot tencent-color google dalle alibaba deepmind bfl stability baidu bytedance claude cohere deepseek fireworks gemini gemma github grok hunyuan ibm kimi ling liquid meta microsoft minimax mistral morph nousresearch nova nvidia openai perplexity qwen reka relace sakana stepfun upstage venice xiaomimimo zai'.split(
    ' ',
  )
const icon = computed(() => {
  const map: Record<string, string> = {
    Moonshot: 'moonshot',
    'Z.ai': 'zai',
    'Mistral AI': 'mistral',
    'Stability AI': 'stability',
    '01.AI': 'yi',
    'Technology Innovation Institute': 'tii',
    'Cerebras Systems': 'cerebras',
  }
  const { brand } = props.model
  const provider = brand.toLowerCase()
  const file = map[brand] || icons[provider] || provider
  return available.includes(file) ? file : null
})
</script>
<template>
  <img
    v-if="icon"
    class="logo"
    :class="{
      mono: [
        'anthropic',
        'moonshot',
        'xai',
        'openai',
        'grok',
        'zai',
        'xiaomimimo',
        'liquid',
        'kimi',
        'bfl',
      ].includes(icon),
    }"
    :src="'/logos/' + icon + '.svg'"
    alt=""
  />
  <span v-else class="logo initial">{{ (model.brand || model.name)[0] }}</span>
</template>

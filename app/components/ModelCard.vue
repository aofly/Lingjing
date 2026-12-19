<script setup lang="ts">
import {
  Bookmark,
  Plus,
  Check,
  BrainCircuit,
  Layers3,
  LockKeyholeOpen,
  MessageSquareText,
  Wrench,
  Image,
  Video,
  AudioLines,
} from 'lucide-vue-next'
const props = defineProps<{ model: Model }>()
const { save, saved, compare, selection } = useLibrary()
const selected = computed(() => selection.value.includes(props.model.id))
const tags = computed(() => {
  const m = props.model
  const out = media(m)
  const badges = []
  if (out !== 'text')
    badges.push({
      name: modeNames[out] + '生成',
      icon: out === 'audio' ? AudioLines : out === 'image' ? Image : Video,
      color: 'blue',
    })
  else badges.push({ name: '语言模型', icon: MessageSquareText, color: 'blue' })
  if (m.inputs.length > 1) badges.push({ name: '多模态', icon: Layers3, color: 'purple' })
  if (m.reasoning) badges.push({ name: '深度推理', icon: BrainCircuit, color: 'amber' })
  if (m.open) badges.push({ name: '开放权重', icon: LockKeyholeOpen, color: 'green' })
  else if (m.tools && badges.length < 3) badges.push({ name: '工具调用', icon: Wrench, color: 'green' })
  return badges
})
</script>
<template>
  <article class="card panel">
    <div class="identity flex items-center">
      <Logo :model="model" />
      <div class="min-w-0">
        <h2>
          <NuxtLink :title="model.name" :to="detail(model)" class="stretched">{{ model.name }}</NuxtLink>
        </h2>
        <div class="publisher">{{ model.provider }}</div>
      </div>
    </div>
    <button
      class="bookmark"
      :aria-label="saved.includes(model.id) ? '取消收藏' : '收藏 ' + model.name"
      :aria-pressed="saved.includes(model.id)"
      @click="save(model.id)"
    >
      <Bookmark :fill="saved.includes(model.id) ? 'currentColor' : 'none'" />
    </button>
    <div class="tags flex items-center flex-wrap">
      <span v-for="tag in tags" :key="tag.name" :class="tag.color"
        ><component :is="tag.icon" />{{ tag.name }}</span
      >
    </div>
    <div class="specs flex items-center">
      <div :title="model.context.toLocaleString('en-US') + ' tokens'">
        <small>上下文</small><b>{{ contextSize(model.context) }}</b>
      </div>
      <template v-if="model.input !== null">
        <div>
          <small>输入 / 1M</small><b>{{ money(model.input) }}</b>
        </div>
        <div>
          <small>输出 / 1M</small><b>{{ money(model.output) }}</b>
        </div>
      </template>
      <div v-else class="grow">
        <small>每次请求</small><b>{{ money(model.request) }}</b>
      </div>
      <button
        class="add flex items-center"
        :class="{ active: selected }"
        :aria-pressed="selected"
        @click="compare(model.id)"
      >
        <Check v-if="selected" /><Plus v-else />{{ selected ? '已选' : '对比' }}
      </button>
    </div>
  </article>
</template>

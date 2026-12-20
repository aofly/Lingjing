<script setup lang="ts">
import { Bookmark, Plus, Check, CalendarDays } from 'lucide-vue-next'
const props = defineProps<{ model: Model; illustrated?: boolean }>()
const { save, saved, compare, selection } = useLibrary()
const selected = computed(() => selection.value.includes(props.model.id))
const entry = computed(() => epochById.get(props.model.id))
const tags = computed(() => {
  const m = props.model
  if (entry.value)
    return [
      'ECI ' + metricText(entry.value, 'eci'),
      ...(m.tags.length ? m.tags.slice(0, 2) : [entry.value.series]),
    ]
  return m.tags.length
    ? m.tags
    : [
        modeNames[media(m)] + '生成',
        m.inputs.length > 1 ? '多模态' : '',
        m.reasoning ? '深度推理' : '',
        m.open ? '开放权重' : '',
      ].filter(Boolean)
})
</script>
<template>
  <article class="card panel" :class="{ illustrated }">
    <div class="identity flex items-center">
      <Logo :model="model" />
      <div class="min-w-0">
        <h2>
          <NuxtLink :title="model.name" :to="detail(model)" class="stretched">{{
            illustrated ? model.name.split(' · ')[0] : model.name
          }}</NuxtLink>
        </h2>
        <div class="publisher">
          {{ model.provider }}{{ model.weightConflict ? ' · 权重标注有差异' : '' }}
        </div>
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
    <p v-if="model.description" class="abstract">{{ model.description }}</p>
    <div class="tags flex items-center flex-wrap">
      <span v-for="tag in tags" :key="tag">{{ tag }}</span>
    </div>
    <div class="specs flex items-center">
      <div class="event-label flex items-center gap-2">
        <CalendarDays :size="15" v-if="model.released" />{{
          model.official ? displayDate(model) : entry ? 'Epoch · ' + entry.date : '平台补充'
        }}
        {{ model.event }}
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

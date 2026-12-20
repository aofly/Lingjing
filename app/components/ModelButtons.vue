<script setup lang="ts">
import { Bookmark, GitCompareArrows } from 'lucide-vue-next'
defineProps<{ id: string }>()
const { save, compare, saved, selection } = useLibrary()
</script>
<template>
  <div class="flex gap-3">
    <button
      :class="{ blue: saved.includes(id) }"
      @click="save(id)"
      :aria-label="saved.includes(id) ? '已收藏' : '收藏'"
      :title="saved.includes(id) ? '取消收藏' : '收藏'"
    >
      <Bookmark :fill="saved.includes(id) ? 'currentColor' : 'none'" />
    </button>
    <button
      :class="{ blue: selection.includes(id) }"
      :aria-label="selection.includes(id) ? '取消对比' : '加入对比'"
      title="模型对比"
      @click="compare(id)"
    >
      <GitCompareArrows />
    </button>
  </div>
</template>

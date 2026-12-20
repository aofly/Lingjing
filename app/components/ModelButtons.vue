<script setup lang="ts">
import { GitCompareArrows } from 'lucide-vue-next'
defineProps<{ id: string }>()
const { compare, selection } = useLibrary()
</script>
<template>
  <div class="flex gap-3">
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

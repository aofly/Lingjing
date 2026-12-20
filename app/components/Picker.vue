<script setup lang="ts">
const props = defineProps<{ label: string; options: { id: string; title: string }[] }>()
const selected = defineModel<string[]>({ required: true })
const q = ref(''),
  box = ref<HTMLDetailsElement>()
const list = computed(() =>
  props.options.filter((o) => o.title.toLowerCase().includes(q.value.trim().toLowerCase())),
)
function outside(e: Event) {
  if (!box.value?.contains(e.target as Node) && box.value) box.value.open = false
}
onMounted(() => document.addEventListener('click', outside))
onBeforeUnmount(() => document.removeEventListener('click', outside))
</script>
<template>
  <details ref="box" class="picker" @keydown.esc="box!.open = false">
    <summary :class="{ blue: selected.length }">{{ label }} {{ selected.length || '' }} ﹀</summary>
    <div class="popup panel">
      <input type="search" v-model="q" :placeholder="'搜索' + label" :aria-label="'搜索' + label" />
      <div class="menu">
        <label v-for="o in list" :key="o.id"
          ><input v-model="selected" type="checkbox" :value="o.id" />{{ o.title }}</label
        >
        <p v-if="!list.length">未找到</p>
      </div>
      <div class="flex justify-between">
        <button @click="selected = []">清除</button
        ><button class="blue" @click="box!.open = false">完成</button>
      </div>
    </div>
  </details>
</template>

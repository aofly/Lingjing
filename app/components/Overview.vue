<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next'
import summary from '../../generated/summary.json'
</script>
<template>
  <section class="chapter">
    <div class="section-head">
      <h2>全球 AI 发展概览</h2>
      <NuxtLink to="/about">Epoch AI · 样本与口径 →</NuxtLink>
    </div>
    <div class="scope-grid">
      <NuxtLink v-for="(entry, key) in fields" :to="'/' + key">
        <div class="flex items-center justify-between">
          <h3>{{ entry.title }}</h3>
          <ArrowUpRight :size="18" />
        </div>
        <strong>{{ summary[key].value }}</strong>
        <p>{{ summary[key].name }}</p>
        <small>{{ summary[key].day }}</small>
      </NuxtLink>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const isDetail = computed(() => route.name === 'event-detail')
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <router-link to="/" class="brand">活动档案工作台</router-link>
      <span v-if="isDetail" class="crumb">/ 活动详情</span>
    </header>
    <main class="main">
      <router-view />
    </main>
  </div>
</template>

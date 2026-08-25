<script setup>
import { provide, reactive } from 'vue'

// App-wide toast bus injected into child views via provide/inject.
const toast = reactive({ text: '', type: '', timer: null })
function notify(text, type = '') {
  toast.text = text
  toast.type = type
  if (toast.timer) clearTimeout(toast.timer)
  toast.timer = setTimeout(() => (toast.text = ''), 2600)
}
provide('notify', notify)
</script>

<template>
  <header class="app-header">
    <h1>活动档案协作平台</h1>
    <span class="sub">活动 · 场次 · 报名 · 素材 · 审阅留痕</span>
    <span class="spacer"></span>
    <router-link to="/" style="color:#93c5fd">工作台</router-link>
  </header>

  <router-view />

  <div v-if="toast.text" class="toast" :class="toast.type">{{ toast.text }}</div>
</template>

<script setup>
import { ref } from 'vue'
import { getActor, setActor } from './api.js'
import { toastState } from './toast.js'

const actor = ref(getActor())
function onActorInput() {
  setActor(actor.value.trim() || '协作员')
}
</script>

<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="logo"><span class="dot"></span>活动档案协作台</div>
      <nav>
        <router-link to="/">工作台</router-link>
        <router-link to="/events">活动列表</router-link>
      </nav>
      <div class="actor-box">
        <label>当前操作人（留痕署名）</label>
        <input v-model="actor" @change="onActorInput" placeholder="输入姓名" />
      </div>
    </aside>
    <main class="main">
      <router-view />
    </main>
    <transition name="fade">
      <div v-if="toastState.visible" class="toast" :class="{ error: toastState.type === 'error' }">
        {{ toastState.message }}
      </div>
    </transition>
  </div>
</template>

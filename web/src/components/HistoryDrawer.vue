<script setup>
import { ref, watch } from 'vue'
import { api } from '../api'

const props = defineProps({
  eventId: { type: Number, required: true },
})
const emit = defineEmits(['close'])

const list = ref([])
const error = ref('')
const loading = ref(false)

const ACTION_LABEL = {
  create: '创建', update: '更新', status: '状态变更', review: '审阅', material: '素材登记',
}
const ENTITY_LABEL = {
  event: '活动', session: '场次', registration: '报名', review: '审阅', session_review: '场次审阅',
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    list.value = await api.eventHistory(props.eventId)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch(() => props.eventId, load, { immediate: true })
</script>

<template>
  <div class="drawer-wrap">
    <div class="drawer-mask" @click="emit('close')"></div>
    <div class="drawer" style="width:480px">
      <div class="drawer-head">
        <h3>历史记录</h3>
        <div class="row">
          <button class="small" @click="load">刷新</button>
          <button class="close-x" @click="emit('close')">✕</button>
        </div>
      </div>
      <div class="drawer-body">
        <div v-if="error" class="error-tip">{{ error }}</div>
        <div v-if="!loading && list.length === 0" class="empty">暂无历史记录</div>
        <ul class="timeline">
          <li v-for="h in list" :key="h.id">
            <div class="t-summary">
              <span class="badge">{{ ENTITY_LABEL[h.entity_type] || h.entity_type }} · {{ ACTION_LABEL[h.action] || h.action }}</span>
              {{ h.summary }}
            </div>
            <div class="t-meta">{{ h.created_at }}</div>
            <details v-if="h.snapshot && Object.keys(h.snapshot).length">
              <summary>查看快照</summary>
              <pre>{{ JSON.stringify(h.snapshot, null, 2) }}</pre>
            </details>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

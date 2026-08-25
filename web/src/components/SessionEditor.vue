<script setup>
import { ref, watch } from 'vue'
import { api } from '../api'
import { SESSION_STATUS, label } from '../labels'

const props = defineProps({
  session: { type: Object, default: null }, // null 表示新建
  eventId: { type: Number, required: true },
})
const emit = defineEmits(['close', 'saved'])

const form = ref({ name: '', start_time: '', end_time: '', location: '', capacity: 0 })
const error = ref('')
const saving = ref(false)

watch(
  () => props.session,
  (s) => {
    form.value = s
      ? { name: s.name, start_time: s.start_time, end_time: s.end_time, location: s.location, capacity: s.capacity }
      : { name: '', start_time: '', end_time: '', location: '', capacity: 0 }
    error.value = ''
  },
  { immediate: true }
)

async function save() {
  error.value = ''
  if (!form.value.name.trim()) {
    error.value = '请填写场次名称'
    return
  }
  saving.value = true
  try {
    if (props.session) {
      await api.updateSession(props.session.id, form.value)
    } else {
      await api.createSession(props.eventId, form.value)
    }
    emit('saved')
    emit('close')
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="overlay" @click.self="emit('close')">
    <div class="modal">
      <h3>{{ session ? '编辑场次' : '新增场次' }}</h3>
      <label class="field"><span>场次名称 *</span><input v-model="form.name" placeholder="如：第一场 · 上午场" /></label>
      <div class="row">
        <label class="field grow"><span>开始时间</span><input v-model="form.start_time" type="datetime-local" /></label>
        <label class="field grow"><span>结束时间</span><input v-model="form.end_time" type="datetime-local" /></label>
      </div>
      <label class="field"><span>地点</span><input v-model="form.location" placeholder="场次地点" /></label>
      <label class="field"><span>容量（0 为不限）</span><input v-model.number="form.capacity" type="number" min="0" /></label>
      <div v-if="session" class="muted" style="margin-bottom:12px">
        当前状态：<span class="badge" :class="session.status">{{ label(SESSION_STATUS, session.status) }}</span>
        （状态请在列表中切换）
      </div>
      <div v-if="error" class="error-tip">{{ error }}</div>
      <div class="modal-actions">
        <button @click="emit('close')">取消</button>
        <button class="primary" :disabled="saving" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

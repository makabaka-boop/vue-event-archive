<script setup>
import { reactive, ref, watch } from 'vue'
import { api } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ show: Boolean, eventId: Number, session: Object })
const emit = defineEmits(['close', 'saved'])

const form = reactive({ name: '', start_time: '', end_time: '', location: '', capacity: 100 })
const saving = ref(false)

function toInput(v) {
  return v ? v.replace(' ', 'T').slice(0, 16) : ''
}
function toStore(v) {
  return v ? v.replace('T', ' ') : ''
}

watch(
  () => props.show,
  (val) => {
    if (val) {
      form.name = props.session?.name || ''
      form.start_time = toInput(props.session?.start_time || '')
      form.end_time = toInput(props.session?.end_time || '')
      form.location = props.session?.location || ''
      form.capacity = props.session?.capacity || 100
    }
  }
)

async function submit() {
  if (!form.name.trim()) {
    toast('请填写场次名称', 'error')
    return
  }
  const payload = {
    name: form.name.trim(),
    start_time: toStore(form.start_time),
    end_time: toStore(form.end_time),
    location: form.location.trim(),
    capacity: Number(form.capacity) || 0
  }
  saving.value = true
  try {
    if (props.session) {
      await api.put(`/sessions/${props.session.id}`, payload)
      toast('场次已更新')
    } else {
      await api.post(`/events/${props.eventId}/sessions`, payload)
      toast('场次已添加')
    }
    emit('saved')
    emit('close')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <transition name="fade">
    <div v-if="show" class="overlay" @click.self="emit('close')">
      <div class="modal">
        <div class="modal-h">
          <span>{{ session ? '编辑场次' : '新增场次' }}</span>
          <button class="btn ghost sm" @click="emit('close')">✕</button>
        </div>
        <div class="modal-b">
          <div class="field">
            <label>场次名称 *</label>
            <input class="input" v-model="form.name" placeholder="例如：上午主论坛 / 工作坊 A" />
          </div>
          <div class="field" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div>
              <label>开始时间</label>
              <input class="input" type="datetime-local" v-model="form.start_time" />
            </div>
            <div>
              <label>结束时间</label>
              <input class="input" type="datetime-local" v-model="form.end_time" />
            </div>
          </div>
          <div class="field" style="display:grid;grid-template-columns:2fr 1fr;gap:12px">
            <div>
              <label>场次地点</label>
              <input class="input" v-model="form.location" placeholder="例如：A 厅 / 3 号会议室" />
            </div>
            <div>
              <label>人数上限</label>
              <input class="input" type="number" min="0" v-model="form.capacity" />
            </div>
          </div>
        </div>
        <div class="modal-f">
          <button class="btn" @click="emit('close')">取消</button>
          <button class="btn primary" :disabled="saving" @click="submit">
            {{ session ? '保存修改' : '添加场次' }}
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>

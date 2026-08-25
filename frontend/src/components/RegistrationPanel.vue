<script setup>
import { reactive, ref } from 'vue'
import { api } from '../api.js'
import { REG_STATUS, fmt } from '../constants.js'
import StatusBadge from './StatusBadge.vue'

const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['updated', 'error'])

const showForm = ref(false)
const form = reactive({ applicant: '', contact: '', note: '', session_id: '' })
const statusFlow = ['pending', 'confirmed', 'cancelled']

function sessionName(id) {
  const s = props.event.sessions.find((x) => x.id === id)
  return s ? s.name : '未指定场次'
}

async function submit() {
  if (!form.applicant.trim()) { emit('error', '请填写报名人'); return }
  try {
    const ev = await api.createRegistration(props.event.id, { ...form })
    Object.assign(form, { applicant: '', contact: '', note: '', session_id: '' })
    showForm.value = false
    emit('updated', ev, '报名已提交')
  } catch (e) { emit('error', e.message) }
}

async function changeStatus(r, status) {
  try {
    const ev = await api.setRegistrationStatus(r.id, status)
    emit('updated', ev, '报名状态已更新')
  } catch (e) { emit('error', e.message) }
}
</script>

<template>
  <div class="card">
    <div class="inline">
      <h2 style="margin:0">报名信息</h2>
      <span class="spacer"></span>
      <button class="small primary" @click="showForm = !showForm">+ 新增报名</button>
    </div>

    <div v-if="showForm" class="card" style="margin-top:12px;background:#fafafa">
      <div class="row">
        <label class="field col"><span>报名人 *</span><input v-model="form.applicant" /></label>
        <label class="field col"><span>联系方式</span><input v-model="form.contact" /></label>
      </div>
      <div class="row">
        <label class="field col"><span>报名场次</span>
          <select v-model="form.session_id">
            <option value="">不指定</option>
            <option v-for="s in event.sessions" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </label>
        <label class="field col"><span>备注</span><input v-model="form.note" /></label>
      </div>
      <div class="inline" style="justify-content:flex-end">
        <button @click="showForm = false">取消</button>
        <button class="primary" @click="submit">提交报名</button>
      </div>
    </div>

    <table v-if="event.registrations.length" style="margin-top:12px">
      <thead>
        <tr><th>报名人</th><th>场次</th><th>联系方式</th><th>状态</th><th>操作</th></tr>
      </thead>
      <tbody>
        <tr v-for="r in event.registrations" :key="r.id">
          <td>
            {{ r.applicant }}
            <div class="tiny muted" v-if="r.note">{{ r.note }}</div>
          </td>
          <td class="tiny">{{ r.session_id ? sessionName(r.session_id) : '—' }}</td>
          <td class="tiny">{{ r.contact || '—' }}</td>
          <td><StatusBadge :map="REG_STATUS" :value="r.status" /></td>
          <td class="inline">
            <button v-for="s in statusFlow" :key="s" class="small"
                    :disabled="r.status === s" @click="changeStatus(r, s)">
              {{ REG_STATUS[s].label }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>
    <div v-else class="empty tiny">还没有报名记录。</div>
  </div>
</template>

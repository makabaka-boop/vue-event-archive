<script setup>
import { reactive, ref } from 'vue'
import { api } from '../api.js'
import { SESSION_STATUS, fmt } from '../constants.js'
import StatusBadge from './StatusBadge.vue'

const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['updated', 'error'])

const statusOptions = Object.entries(SESSION_STATUS)
const blank = () => ({ name: '', location: '', start_time: '', capacity: 0, status: 'planned' })

const editingId = ref(null)          // null = not editing, 'new' = creating
const form = reactive(blank())

function startCreate() {
  editingId.value = 'new'
  Object.assign(form, blank())
}
function startEdit(s) {
  editingId.value = s.id
  Object.assign(form, {
    name: s.name, location: s.location, start_time: s.start_time,
    capacity: s.capacity, status: s.status
  })
}
function cancel() { editingId.value = null }

async function save() {
  if (!form.name.trim()) { emit('error', '请填写场次名称'); return }
  try {
    const ev = editingId.value === 'new'
      ? await api.createSession(props.event.id, { ...form })
      : await api.updateSession(editingId.value, { ...form })
    editingId.value = null
    emit('updated', ev, '场次已保存')
  } catch (e) { emit('error', e.message) }
}

async function remove(s) {
  if (!confirm(`删除场次「${s.name}」？`)) return
  try {
    const ev = await api.deleteSession(s.id)
    emit('updated', ev, '场次已删除')
  } catch (e) { emit('error', e.message) }
}
</script>

<template>
  <div class="card">
    <div class="inline">
      <h2 style="margin:0">场次安排</h2>
      <span class="spacer"></span>
      <button class="small primary" @click="startCreate" :disabled="editingId === 'new'">+ 新增场次</button>
    </div>

    <table v-if="event.sessions.length" style="margin-top:12px">
      <thead>
        <tr><th>名称</th><th>地点</th><th>时间</th><th>容量</th><th>状态</th><th></th></tr>
      </thead>
      <tbody>
        <tr v-for="s in event.sessions" :key="s.id">
          <td>{{ s.name }}</td>
          <td>{{ s.location || '—' }}</td>
          <td class="tiny">{{ s.start_time || '—' }}</td>
          <td>{{ s.capacity || '—' }}</td>
          <td><StatusBadge :map="SESSION_STATUS" :value="s.status" /></td>
          <td class="inline">
            <button class="small" @click="startEdit(s)">编辑</button>
            <button class="small danger" @click="remove(s)">删除</button>
          </td>
        </tr>
      </tbody>
    </table>
    <div v-else class="empty tiny">还没有场次，点击「新增场次」。</div>

    <!-- inline editor -->
    <div v-if="editingId" class="card" style="margin-top:14px;background:#fafafa">
      <h3>{{ editingId === 'new' ? '新增场次' : '编辑场次' }}</h3>
      <div class="row">
        <label class="field col"><span>名称 *</span><input v-model="form.name" /></label>
        <label class="field col"><span>地点</span><input v-model="form.location" /></label>
      </div>
      <div class="row">
        <label class="field col"><span>开始时间</span>
          <input v-model="form.start_time" placeholder="2026-09-10 09:30" /></label>
        <label class="field col"><span>容量</span>
          <input type="number" v-model.number="form.capacity" /></label>
        <label class="field col"><span>状态</span>
          <select v-model="form.status">
            <option v-for="[k, v] in statusOptions" :key="k" :value="k">{{ v.label }}</option>
          </select>
        </label>
      </div>
      <div class="inline" style="justify-content:flex-end">
        <button @click="cancel">取消</button>
        <button class="primary" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

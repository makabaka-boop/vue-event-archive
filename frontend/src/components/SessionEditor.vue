<template>
  <div class="card">
    <div class="card-title">
      <span>场次安排</span>
      <button class="btn-sm" @click="openCreate">+ 添加场次</button>
    </div>

    <div v-if="sessions.length === 0" class="empty">还没有场次，点击上方添加</div>

    <div v-for="s in sessions" :key="s.id" class="session-item" :class="{ expanded: expandedId === s.id }">
      <div class="flex-between clickable" @click="toggle(s.id)">
        <div>
          <div class="sname">{{ s.name }}</div>
          <div class="smeta">
            <span v-if="s.start_time">🕐 {{ s.start_time }}<template v-if="s.end_time"> ~ {{ s.end_time }}</template></span>
            <span v-if="s.location">📍 {{ s.location }}</span>
            <span v-if="s.capacity">👥 容量 {{ s.capacity }}</span>
          </div>
        </div>
        <div class="flex gap-8" @click.stop>
          <span class="badge" :class="statusClass(s.status)">{{ STATUS_LABELS[s.status] || s.status }}</span>
          <button class="btn-ghost btn-sm" @click="openEdit(s)">编辑</button>
          <button class="btn-ghost btn-sm" style="color:#dc2626" @click="remove(s)">删除</button>
        </div>
      </div>

      <div v-if="expandedId === s.id" style="margin-top:14px; border-top:1px solid #e5e7eb; padding-top:14px;">
        <div class="flex-between mb-12">
          <strong style="font-size:14px;">报名名单（{{ regMap[s.id]?.length || 0 }}）</strong>
          <button class="btn-sm btn-secondary" @click="openReg(s)">+ 新增报名</button>
        </div>
        <div v-if="!regMap[s.id] || regMap[s.id].length === 0" class="text-muted text-sm" style="padding:8px 0;">
          暂无报名
        </div>
        <div v-for="r in regMap[s.id]" :key="r.id" class="reg-item">
          <div>
            <span class="rname">{{ r.name }}</span>
            <span v-if="r.company" class="rinfo" style="margin-left:8px">{{ r.company }}</span>
            <span v-if="r.phone" class="rinfo" style="margin-left:8px">{{ r.phone }}</span>
          </div>
          <div class="flex gap-8">
            <span class="badge" :class="statusClass(r.status)">{{ STATUS_LABELS[r.status] || r.status }}</span>
            <select :value="r.status" @change="changeRegStatus(r, $event.target.value)"
                    style="width:auto; padding:2px 6px; font-size:12px;">
              <option value="pending">待确认</option>
              <option value="confirmed">已确认</option>
              <option value="rejected">已拒绝</option>
              <option value="checked_in">已签到</option>
            </select>
            <button class="btn-ghost btn-sm" style="color:#dc2626" @click="removeReg(r)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal">
        <div class="modal-title">{{ editing ? '编辑场次' : '添加场次' }}</div>
        <div class="mb-12">
          <label>场次名称 *</label>
          <input v-model="form.name" placeholder="例如：主论坛 / 上午场" />
        </div>
        <div class="row mb-12">
          <div>
            <label>开始时间</label>
            <input v-model="form.start_time" placeholder="2026-09-01 09:00" />
          </div>
          <div>
            <label>结束时间</label>
            <input v-model="form.end_time" placeholder="2026-09-01 12:00" />
          </div>
        </div>
        <div class="row mb-12">
          <div>
            <label>地点</label>
            <input v-model="form.location" placeholder="会议室 / 线上链接" />
          </div>
          <div>
            <label>容量</label>
            <input v-model.number="form.capacity" type="number" min="0" placeholder="0" />
          </div>
        </div>
        <div class="mb-12" v-if="editing">
          <label>状态</label>
          <select v-model="form.status">
            <option value="planning">筹备中</option>
            <option value="open">报名中</option>
            <option value="closed">已结束</option>
            <option value="cancelled">已取消</option>
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn-secondary" @click="showModal = false">取消</button>
          <button @click="submit" :disabled="!form.name.trim()">{{ editing ? '保存' : '添加' }}</button>
        </div>
      </div>
    </div>

    <div v-if="showRegModal" class="modal-mask" @click.self="showRegModal = false">
      <div class="modal">
        <div class="modal-title">新增报名 - {{ currentSession?.name }}</div>
        <div class="mb-12">
          <label>姓名 *</label>
          <input v-model="regForm.name" placeholder="报名人姓名" />
        </div>
        <div class="row mb-12">
          <div>
            <label>手机号</label>
            <input v-model="regForm.phone" placeholder="138xxxx" />
          </div>
          <div>
            <label>邮箱</label>
            <input v-model="regForm.email" placeholder="name@example.com" />
          </div>
        </div>
        <div class="mb-12">
          <label>公司/单位</label>
          <input v-model="regForm.company" placeholder="选填" />
        </div>
        <div class="mb-12">
          <label>备注</label>
          <textarea v-model="regForm.note" placeholder="特殊需求等"></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn-secondary" @click="showRegModal = false">取消</button>
          <button @click="submitReg" :disabled="!regForm.name.trim()">提交报名</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { api, STATUS_LABELS, statusClass } from '../api'

const props = defineProps({
  eventId: { type: Number, required: true },
  sessions: { type: Array, default: () => [] },
})
const emit = defineEmits(['refresh'])

const expandedId = ref(null)
const showModal = ref(false)
const editing = ref(null)
const form = reactive({ name: '', start_time: '', end_time: '', location: '', capacity: 0, status: 'planning' })

const showRegModal = ref(false)
const currentSession = ref(null)
const regForm = reactive({ name: '', phone: '', email: '', company: '', note: '' })
const regMap = reactive({})

function toggle(id) {
  expandedId.value = expandedId.value === id ? null : id
  if (!regMap[id]) {
    loadRegs(id)
  }
}

async function loadRegs(sessionId) {
  try {
    const s = await api.getSession(sessionId)
    regMap[sessionId] = s.registrations || []
  } catch (e) {
    console.error(e)
  }
}

function openCreate() {
  editing.value = null
  Object.assign(form, { name: '', start_time: '', end_time: '', location: '', capacity: 0, status: 'planning' })
  showModal.value = true
}

function openEdit(s) {
  editing.value = s
  Object.assign(form, {
    name: s.name, start_time: s.start_time, end_time: s.end_time,
    location: s.location, capacity: s.capacity, status: s.status,
  })
  showModal.value = true
}

async function submit() {
  try {
    if (editing.value) {
      await api.updateSession(editing.value.id, { ...form })
    } else {
      await api.createSession({ event_id: props.eventId, ...form })
    }
    showModal.value = false
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}

async function remove(s) {
  if (!confirm(`确定删除场次「${s.name}」吗？相关报名也会一并删除。`)) return
  try {
    await api.deleteSession(s.id)
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}

function openReg(s) {
  currentSession.value = s
  Object.assign(regForm, { name: '', phone: '', email: '', company: '', note: '' })
  showRegModal.value = true
}

async function submitReg() {
  try {
    await api.createRegistration({ session_id: currentSession.value.id, ...regForm })
    showRegModal.value = false
    await loadRegs(currentSession.value.id)
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}

async function changeRegStatus(r, status) {
  try {
    await api.updateRegistration(r.id, { status })
    await loadRegs(r.session_id)
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}

async function removeReg(r) {
  if (!confirm('确定删除该报名吗？')) return
  try {
    await api.deleteRegistration(r.id)
    await loadRegs(r.session_id)
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}
</script>

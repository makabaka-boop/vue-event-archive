<script setup>
import { reactive } from 'vue'
import { api } from '../api.js'
import { REVIEW_DECISION, fmt } from '../constants.js'
import StatusBadge from './StatusBadge.vue'

const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['updated', 'error'])

const form = reactive({ reviewer: '', decision: 'comment', body: '', session_id: '' })
const decisions = Object.entries(REVIEW_DECISION)

function sessionName(id) {
  const s = props.event.sessions.find((x) => x.id === id)
  return s ? s.name : ''
}

async function submit() {
  if (!form.body.trim()) { emit('error', '请填写审阅意见'); return }
  try {
    const ev = await api.createReview(props.event.id, { ...form })
    Object.assign(form, { reviewer: '', decision: 'comment', body: '', session_id: '' })
    emit('updated', ev, '审阅意见已提交')
  } catch (e) { emit('error', e.message) }
}
</script>

<template>
  <div class="card">
    <h2>审阅侧栏</h2>

    <label class="field"><span>审阅人</span><input v-model="form.reviewer" placeholder="姓名" /></label>
    <div class="row">
      <label class="field col"><span>结论</span>
        <select v-model="form.decision">
          <option v-for="[k, v] in decisions" :key="k" :value="k">{{ v.label }}</option>
        </select>
      </label>
      <label class="field col"><span>针对</span>
        <select v-model="form.session_id">
          <option value="">整个活动</option>
          <option v-for="s in event.sessions" :key="s.id" :value="s.id">场次：{{ s.name }}</option>
        </select>
      </label>
    </div>
    <label class="field"><span>意见 *</span>
      <textarea v-model="form.body" placeholder="填写审阅意见…"></textarea></label>
    <div class="inline" style="justify-content:flex-end">
      <button class="primary" @click="submit">提交意见</button>
    </div>

    <h3 style="margin-top:18px">审阅记录</h3>
    <div v-if="!event.reviews.length" class="empty tiny">还没有审阅意见。</div>
    <div v-else class="stack">
      <div v-for="r in event.reviews" :key="r.id"
           style="border:1px solid var(--border);border-radius:8px;padding:10px">
        <div class="inline">
          <StatusBadge :map="REVIEW_DECISION" :value="r.decision" />
          <span class="tiny muted" v-if="r.session_id">场次：{{ sessionName(r.session_id) }}</span>
          <span class="tiny muted" v-else>整个活动</span>
        </div>
        <div style="margin:6px 0">{{ r.body }}</div>
        <div class="tiny muted">{{ r.reviewer || '匿名' }} · {{ fmt(r.created_at) }}</div>
      </div>
    </div>
  </div>
</template>

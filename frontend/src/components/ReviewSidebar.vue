<template>
  <div class="card sidebar">
    <div class="card-title">审阅意见</div>

    <div class="mb-12">
      <textarea v-model="form.content" placeholder="写下审阅意见..." style="min-height:70px"></textarea>
    </div>
    <div class="row mb-12">
      <div>
        <label style="font-size:12px">作者</label>
        <input v-model="form.author" placeholder="姓名" style="padding:6px 10px" />
      </div>
      <div>
        <label style="font-size:12px">结果</label>
        <select v-model="form.result" style="padding:6px 10px">
          <option value="comment">意见</option>
          <option value="approve">通过</option>
          <option value="reject">驳回</option>
        </select>
      </div>
    </div>
    <div class="mb-12">
      <label style="font-size:12px">关联场次</label>
      <select v-model="form.session_id" style="padding:6px 10px">
        <option :value="null">活动整体</option>
        <option v-for="s in sessions" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
    </div>
    <button class="btn-sm" style="width:100%" @click="submit" :disabled="!form.content.trim()">提交审阅</button>

    <div style="margin-top:16px">
      <div v-if="reviews.length === 0" class="empty" style="padding:16px 0">暂无审阅意见</div>
      <div v-for="r in reviews" :key="r.id" class="review-item">
        <div class="review-head">
          <div>
            <span class="review-author">{{ r.author || '匿名' }}</span>
            <span v-if="r.session_id" class="entity-tag session" style="margin-left:6px">
              {{ sessionName(r.session_id) }}
            </span>
          </div>
          <span class="badge" :class="resultClass(r.result)">{{ resultLabel(r.result) }}</span>
        </div>
        <div class="review-content">{{ r.content }}</div>
        <div class="text-muted text-sm" style="margin-top:4px">{{ formatDate(r.created_at) }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { api, REVIEW_RESULT_LABELS } from '../api'

const props = defineProps({
  eventId: { type: Number, required: true },
  reviews: { type: Array, default: () => [] },
  sessions: { type: Array, default: () => [] },
})
const emit = defineEmits(['refresh'])

const form = reactive({ author: '', content: '', result: 'comment', session_id: null })

function resultLabel(r) { return REVIEW_RESULT_LABELS[r] || r }
function resultClass(r) {
  if (r === 'approve') return 'status-confirmed'
  if (r === 'reject') return 'status-rejected'
  return 'status-planning'
}
function sessionName(sid) {
  const s = props.sessions.find((x) => x.id === sid)
  return s ? s.name : ''
}
function formatDate(s) {
  if (!s) return ''
  return s.replace('T', ' ').substring(0, 16)
}

async function submit() {
  try {
    await api.createReview({
      event_id: props.eventId,
      session_id: form.session_id,
      author: form.author,
      content: form.content,
      result: form.result,
    })
    form.content = ''
    form.result = 'comment'
    form.session_id = null
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}
</script>

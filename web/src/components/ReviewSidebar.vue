<script setup>
import { reactive, ref } from 'vue'
import { api, STATUS_LABELS } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ eventId: Number, reviews: Array, sessions: Array })
const emit = defineEmits(['saved'])

const form = reactive({ session_id: '', result: 'changes', author: '', content: '' })
const saving = ref(false)
const showForm = ref(false)

const resultOptions = [
  { value: 'approved', label: '通过' },
  { value: 'changes', label: '需修改' },
  { value: 'rejected', label: '不通过' }
]

async function submit() {
  if (!form.content.trim()) {
    toast('请填写审阅意见', 'error')
    return
  }
  saving.value = true
  try {
    await api.post(`/events/${props.eventId}/reviews`, {
      session_id: form.session_id || null,
      result: form.result,
      author: form.author.trim(),
      content: form.content.trim()
    })
    toast('审阅意见已提交')
    form.content = ''
    form.session_id = ''
    form.result = 'changes'
    showForm.value = false
    emit('saved')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="panel" style="position:sticky;top:0">
    <div class="panel-h">
      <span>审阅意见（{{ reviews.length }}）</span>
      <button class="btn primary sm" @click="showForm = !showForm">
        {{ showForm ? '收起' : '＋ 写审阅意见' }}
      </button>
    </div>

    <div v-if="showForm" style="padding:14px 16px;border-bottom:1px solid var(--border);background:#fafbff">
      <div class="field">
        <label>审阅对象</label>
        <select class="select" v-model="form.session_id">
          <option value="">活动整体</option>
          <option v-for="s in sessions" :key="s.id" :value="s.id">场次：{{ s.name }}</option>
        </select>
      </div>
      <div class="field">
        <label>审阅结论</label>
        <div style="display:flex;gap:8px">
          <button
            v-for="r in resultOptions"
            :key="r.value"
            class="btn sm"
            :class="{ primary: form.result === r.value }"
            style="flex:1"
            @click="form.result = r.value"
          >{{ r.label }}</button>
        </div>
      </div>
      <div class="field">
        <label>署名（留空使用当前操作人）</label>
        <input class="input" v-model="form.author" placeholder="审阅人姓名" />
      </div>
      <div class="field">
        <label>意见内容 *</label>
        <textarea class="textarea" v-model="form.content" placeholder="写下审阅意见、修改要求或结论依据…"></textarea>
      </div>
      <button class="btn primary" style="width:100%" :disabled="saving" @click="submit">提交审阅意见</button>
    </div>

    <div style="padding:10px 16px;max-height:560px;overflow-y:auto">
      <div v-if="!reviews.length" class="empty">还没有审阅意见</div>
      <div
        v-for="v in reviews"
        :key="v.id"
        style="padding:12px 0;border-bottom:1px dashed #eee"
      >
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
          <span class="badge" :class="`badge-review-${v.result}`">{{ STATUS_LABELS.review[v.result] }}</span>
          <span style="font-size:12px;color:var(--text-3)">{{ v.created_at }}</span>
        </div>
        <div style="margin:7px 0;font-size:13px;white-space:pre-wrap">{{ v.content }}</div>
        <div style="font-size:12px;color:var(--text-2)">
          {{ v.author }} · {{ v.session_name ? `场次「${v.session_name}」` : '活动整体' }}
        </div>
      </div>
    </div>
  </div>
</template>

<template>
  <div class="card">
    <div class="card-title">
      <span>历史记录</span>
      <button class="btn-sm btn-secondary" @click="load">刷新</button>
    </div>

    <div v-if="loading" class="empty">加载中...</div>
    <div v-else-if="history.length === 0" class="empty">暂无历史记录</div>
    <div v-else>
      <div v-for="h in history" :key="h.id" class="history-item">
        <div class="history-dot" :style="{ background: dotColor(h.entity_type) }"></div>
        <div class="history-body">
          <div>
            <span class="entity-tag" :class="h.entity_type">{{ entityLabel(h.entity_type) }}</span>
            <span class="history-action">{{ actionLabel(h.action) }}</span>
            <span v-if="h.operator" style="margin-left:6px; color:#6b7280">by {{ h.operator }}</span>
          </div>
          <div class="history-time">{{ formatDate(h.created_at) }}</div>
          <div v-if="h.snapshot && h.snapshot.changes" class="text-sm text-muted" style="margin-top:4px">
            <span v-for="(v, k) in h.snapshot.changes" :key="k" style="margin-right:12px">
              {{ fieldLabel(k) }}: {{ displayValue(k, v) }}
            </span>
          </div>
          <div v-else-if="h.snapshot && h.snapshot.name" class="text-sm text-muted" style="margin-top:4px">
            {{ h.snapshot.name }}
          </div>
          <div v-else-if="h.snapshot && h.snapshot.title" class="text-sm text-muted" style="margin-top:4px">
            {{ h.snapshot.title }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'

const props = defineProps({ eventId: { type: Number, required: true } })
const history = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    history.value = await api.getHistory(props.eventId)
  } catch (e) {
    alert(e.message)
  } finally {
    loading.value = false
  }
}

function entityLabel(t) {
  const map = { event: '活动', session: '场次', registration: '报名', material: '素材', review: '审阅' }
  return map[t] || t
}
function actionLabel(a) {
  const map = { create: '创建', update: '更新', delete: '删除' }
  return map[a] || a
}
function fieldLabel(k) {
  const map = {
    title: '标题', description: '描述', owner: '负责人', status: '状态',
    name: '名称', start_time: '开始时间', end_time: '结束时间',
    location: '地点', capacity: '容量', phone: '电话', email: '邮箱',
    company: '公司', note: '备注', content: '内容', result: '结果',
    url: '链接', kind: '类型',
  }
  return map[k] || k
}
function displayValue(k, v) {
  if (k === 'status') {
    const m = {
      draft: '草稿', published: '已发布', archived: '已归档',
      planning: '筹备中', open: '报名中', closed: '已结束', cancelled: '已取消',
      pending: '待确认', confirmed: '已确认', rejected: '已拒绝', checked_in: '已签到',
    }
    return m[v] || v
  }
  if (v === '' || v === null) return '（空）'
  return String(v)
}
function dotColor(t) {
  const m = { event: '#2563eb', session: '#16a34a', registration: '#d97706', material: '#db2777', review: '#7c3aed' }
  return m[t] || '#6b7280'
}
function formatDate(s) {
  if (!s) return ''
  return s.replace('T', ' ').substring(0, 19)
}

onMounted(load)
defineExpose({ load })
</script>

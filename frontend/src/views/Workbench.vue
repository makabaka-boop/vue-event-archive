<template>
  <div>
    <div class="filter-bar">
      <select v-model="statusFilter" @change="loadEvents">
        <option value="">全部状态</option>
        <option value="draft">草稿</option>
        <option value="published">已发布</option>
        <option value="archived">已归档</option>
      </select>
      <input v-model="keyword" placeholder="搜索活动标题或描述..." @keyup.enter="loadEvents" />
      <button class="btn-secondary btn-sm" @click="loadEvents">搜索</button>
      <div style="flex:1"></div>
      <button @click="showCreate = true">+ 新建活动</button>
    </div>

    <div v-if="loading" class="empty">加载中...</div>
    <div v-else-if="events.length === 0" class="empty">
      暂无活动，点击右上角「新建活动」开始创建
    </div>
    <div v-else class="event-grid">
      <div v-for="ev in events" :key="ev.id" class="event-card" @click="openEvent(ev.id)">
        <div class="flex-between mb-8">
          <span class="badge" :class="statusClass(ev.status)">{{ STATUS_LABELS[ev.status] || ev.status }}</span>
          <span class="text-muted text-sm">{{ formatDate(ev.updated_at) }}</span>
        </div>
        <h3>{{ ev.title }}</h3>
        <div class="desc">{{ ev.description || '暂无描述' }}</div>
        <div class="meta">
          <span>负责人：{{ ev.owner || '未指定' }}</span>
          <span>创建：{{ formatDate(ev.created_at) }}</span>
        </div>
      </div>
    </div>

    <div v-if="showCreate" class="modal-mask" @click.self="showCreate = false">
      <div class="modal">
        <div class="modal-title">新建活动</div>
        <div class="mb-12">
          <label>活动标题 *</label>
          <input v-model="form.title" placeholder="例如：2026 秋季产品发布会" />
        </div>
        <div class="mb-12">
          <label>活动描述</label>
          <textarea v-model="form.description" placeholder="简单介绍活动背景、目标等"></textarea>
        </div>
        <div class="mb-12">
          <label>负责人</label>
          <input v-model="form.owner" placeholder="负责人姓名" />
        </div>
        <div class="modal-actions">
          <button class="btn-secondary" @click="showCreate = false">取消</button>
          <button @click="submitCreate" :disabled="!form.title.trim()">创建</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api, STATUS_LABELS, statusClass } from '../api'

const router = useRouter()
const events = ref([])
const loading = ref(false)
const statusFilter = ref('')
const keyword = ref('')
const showCreate = ref(false)
const form = ref({ title: '', description: '', owner: '' })

async function loadEvents() {
  loading.value = true
  try {
    events.value = await api.listEvents({ status: statusFilter.value, keyword: keyword.value })
  } catch (e) {
    alert(e.message)
  } finally {
    loading.value = false
  }
}

function openEvent(id) {
  router.push({ name: 'event-detail', params: { id } })
}

async function submitCreate() {
  try {
    const ev = await api.createEvent(form.value)
    showCreate.value = false
    form.value = { title: '', description: '', owner: '' }
    router.push({ name: 'event-detail', params: { id: ev.id } })
  } catch (e) {
    alert(e.message)
  }
}

function formatDate(s) {
  if (!s) return ''
  return s.replace('T', ' ').substring(0, 16)
}

onMounted(loadEvents)
</script>

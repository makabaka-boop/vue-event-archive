<template>
  <div v-if="event">
    <div class="back-link" @click="$router.push('/')">← 返回工作台</div>

    <div class="card">
      <div class="detail-header">
        <div style="flex:1; min-width:0">
          <div class="flex gap-12 mb-8">
            <span class="badge" :class="statusClass(event.status)">{{ STATUS_LABELS[event.status] || event.status }}</span>
            <span class="text-muted text-sm">创建于 {{ formatDate(event.created_at) }}</span>
            <span class="text-muted text-sm">更新于 {{ formatDate(event.updated_at) }}</span>
          </div>
          <h2 v-if="!editing">{{ event.title }}</h2>
          <div v-else>
            <input v-model="editForm.title" style="font-size:20px; font-weight:700; margin-bottom:8px" />
          </div>
          <div class="detail-desc" v-if="!editing">{{ event.description || '暂无描述' }}</div>
          <div v-else style="margin-top:8px">
            <textarea v-model="editForm.description" style="min-height:80px"></textarea>
          </div>
          <div class="text-muted text-sm mt-8" v-if="!editing">负责人：{{ event.owner || '未指定' }}</div>
          <div v-else style="margin-top:8px">
            <label style="font-size:13px">负责人</label>
            <input v-model="editForm.owner" />
          </div>
        </div>
        <div class="flex gap-8 flex-wrap">
          <template v-if="!editing">
            <button class="btn-secondary btn-sm" @click="startEdit">编辑信息</button>
            <button v-if="event.status === 'draft'" class="btn-sm" @click="changeStatus('published')">发布活动</button>
            <button v-if="event.status === 'published'" class="btn-secondary btn-sm" @click="changeStatus('archived')">归档</button>
            <button v-if="event.status === 'archived'" class="btn-sm" @click="changeStatus('published')">重新发布</button>
            <button v-if="event.status !== 'draft'" class="btn-sm btn-secondary" @click="changeStatus('draft')">退回草稿</button>
          </template>
          <template v-else>
            <button class="btn-secondary btn-sm" @click="cancelEdit">取消</button>
            <button class="btn-sm" @click="saveEdit">保存</button>
          </template>
        </div>
      </div>
    </div>

    <div class="tabs">
      <div class="tab" :class="{ active: tab === 'main' }" @click="tab = 'main'">场次与素材</div>
      <div class="tab" :class="{ active: tab === 'history' }" @click="tab = 'history'; refreshHistory()">
        历史记录 <span v-if="historyCount > 0" style="margin-left:4px; color:#2563eb">({{ historyCount }})</span>
      </div>
    </div>

    <div v-show="tab === 'main'" class="detail-layout">
      <div>
        <SessionEditor
          :event-id="event.id"
          :sessions="event.sessions"
          @refresh="loadEvent"
        />
        <MaterialArea
          :event-id="event.id"
          :materials="event.materials"
          :sessions="event.sessions"
          @refresh="loadEvent"
        />
      </div>
      <ReviewSidebar
        :event-id="event.id"
        :reviews="event.reviews"
        :sessions="event.sessions"
        @refresh="loadEvent"
      />
    </div>

    <div v-show="tab === 'history'">
      <HistoryView ref="historyRef" :event-id="event.id" @loaded="onHistoryLoaded" />
    </div>
  </div>

  <div v-else-if="loading" class="empty">加载中...</div>
  <div v-else class="empty">活动不存在</div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, STATUS_LABELS, statusClass } from '../api'
import SessionEditor from '../components/SessionEditor.vue'
import MaterialArea from '../components/MaterialArea.vue'
import ReviewSidebar from '../components/ReviewSidebar.vue'
import HistoryView from '../components/HistoryView.vue'

const route = useRoute()
const router = useRouter()
const event = ref(null)
const loading = ref(false)
const tab = ref('main')
const editing = ref(false)
const editForm = reactive({ title: '', description: '', owner: '' })
const historyRef = ref(null)
const historyCount = ref(0)

async function loadEvent() {
  loading.value = true
  try {
    event.value = await api.getEvent(route.params.id)
  } catch (e) {
    alert(e.message)
  } finally {
    loading.value = false
  }
}

function startEdit() {
  Object.assign(editForm, {
    title: event.value.title,
    description: event.value.description,
    owner: event.value.owner,
  })
  editing.value = true
}

function cancelEdit() {
  editing.value = false
}

async function saveEdit() {
  try {
    await api.updateEvent(event.value.id, { ...editForm })
    editing.value = false
    await loadEvent()
  } catch (e) {
    alert(e.message)
  }
}

async function changeStatus(status) {
  const labels = { published: '发布', archived: '归档', draft: '退回草稿' }
  if (!confirm(`确定要${labels[status] || '变更状态'}吗？`)) return
  try {
    await api.updateEvent(event.value.id, { status })
    await loadEvent()
  } catch (e) {
    alert(e.message)
  }
}

async function refreshHistory() {
  if (historyRef.value) {
    await historyRef.value.load()
  }
}

function onHistoryLoaded(items) {
  historyCount.value = items.length
}

function formatDate(s) {
  if (!s) return ''
  return s.replace('T', ' ').substring(0, 16)
}

onMounted(loadEvent)
watch(() => route.params.id, loadEvent)
</script>

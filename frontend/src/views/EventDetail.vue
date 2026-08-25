<script setup>
import { inject, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { EVENT_STATUS, EVENT_STATUS_FLOW, fmt } from '../constants.js'
import StatusBadge from '../components/StatusBadge.vue'
import SessionEditor from '../components/SessionEditor.vue'
import RegistrationPanel from '../components/RegistrationPanel.vue'
import MaterialPanel from '../components/MaterialPanel.vue'
import ReviewSidebar from '../components/ReviewSidebar.vue'
import HistoryViewer from '../components/HistoryViewer.vue'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()
const notify = inject('notify')

const event = ref(null)
const loading = ref(true)
const showHistory = ref(false)

// inline event-info editing
const editingInfo = ref(false)
const infoForm = reactive({ title: '', owner: '', summary: '' })
const statusOptions = EVENT_STATUS_FLOW

async function load() {
  loading.value = true
  try {
    event.value = await api.getEvent(props.id)
  } catch (e) {
    notify(e.message, 'error')
  } finally {
    loading.value = false
  }
}

// Child panels emit the fresh event object after any mutation.
function onUpdated(ev, msg) {
  event.value = ev
  if (msg) notify(msg)
}
function onError(msg) { notify(msg, 'error') }

function startEditInfo() {
  Object.assign(infoForm, {
    title: event.value.title, owner: event.value.owner, summary: event.value.summary
  })
  editingInfo.value = true
}
async function saveInfo() {
  if (!infoForm.title.trim()) { notify('标题不能为空', 'error'); return }
  try {
    event.value = await api.updateEvent(event.value.id, { ...infoForm })
    editingInfo.value = false
    notify('活动信息已保存')
  } catch (e) { notify(e.message, 'error') }
}

async function changeStatus(status) {
  try {
    event.value = await api.setEventStatus(event.value.id, status)
    notify(`活动状态已切换为「${EVENT_STATUS[status].label}」`)
  } catch (e) { notify(e.message, 'error') }
}

onMounted(load)
</script>

<template>
  <div class="container">
    <div class="inline" style="margin-bottom:14px">
      <a href="#" @click.prevent="router.push('/')">← 返回工作台</a>
      <span class="spacer"></span>
      <button @click="showHistory = true" :disabled="!event">查看历史记录</button>
    </div>

    <div v-if="loading" class="card empty">加载中…</div>
    <div v-else-if="!event" class="card empty">活动不存在。</div>

    <template v-else>
      <!-- header / status controls -->
      <div class="card" style="margin-bottom:18px">
        <div v-if="!editingInfo">
          <div class="inline">
            <h2 style="margin:0">{{ event.title }}</h2>
            <StatusBadge :map="EVENT_STATUS" :value="event.status" />
            <span class="spacer"></span>
            <button class="small" @click="startEditInfo">编辑信息</button>
          </div>
          <p class="muted" style="margin:8px 0">{{ event.summary || '（暂无摘要）' }}</p>
          <div class="tiny muted">负责人：{{ event.owner || '—' }} · 更新于 {{ fmt(event.updated_at) }}</div>

          <div class="inline" style="margin-top:12px">
            <span class="tiny muted">切换状态：</span>
            <button v-for="s in statusOptions" :key="s" class="small"
                    :class="{ primary: event.status === s }"
                    :disabled="event.status === s" @click="changeStatus(s)">
              {{ EVENT_STATUS[s].label }}
            </button>
          </div>
        </div>

        <div v-else>
          <label class="field"><span>标题 *</span><input v-model="infoForm.title" /></label>
          <div class="row">
            <label class="field col"><span>负责人</span><input v-model="infoForm.owner" /></label>
          </div>
          <label class="field"><span>摘要</span><textarea v-model="infoForm.summary"></textarea></label>
          <div class="inline" style="justify-content:flex-end">
            <button @click="editingInfo = false">取消</button>
            <button class="primary" @click="saveInfo">保存</button>
          </div>
        </div>
      </div>

      <div class="detail-grid">
        <div class="stack">
          <SessionEditor :event="event" @updated="onUpdated" @error="onError" />
          <RegistrationPanel :event="event" @updated="onUpdated" @error="onError" />
          <MaterialPanel :event="event" @updated="onUpdated" @error="onError" />
        </div>
        <ReviewSidebar :event="event" @updated="onUpdated" @error="onError" />
      </div>
    </template>

    <HistoryViewer v-if="event" :event="event" :open="showHistory"
                   @close="showHistory = false" @error="onError" />
  </div>
</template>

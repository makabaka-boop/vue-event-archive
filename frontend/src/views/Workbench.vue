<script setup>
import { inject, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { EVENT_STATUS, fmt } from '../constants.js'
import StatusBadge from '../components/StatusBadge.vue'

const router = useRouter()
const notify = inject('notify')

const events = ref([])
const loading = ref(false)
const filter = reactive({ status: '', q: '' })

const showCreate = ref(false)
const draft = reactive({ title: '', owner: '', summary: '' })

const statusOptions = Object.entries(EVENT_STATUS)

async function load() {
  loading.value = true
  try {
    const data = await api.listEvents({ status: filter.status, q: filter.q })
    events.value = data.items
  } catch (e) {
    notify(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function submitCreate() {
  if (!draft.title.trim()) { notify('请填写活动标题', 'error'); return }
  try {
    const ev = await api.createEvent({ ...draft })
    notify('活动已创建（草稿）')
    showCreate.value = false
    draft.title = draft.owner = draft.summary = ''
    router.push(`/events/${ev.id}`)
  } catch (e) {
    notify(e.message, 'error')
  }
}

onMounted(load)
</script>

<template>
  <div class="container">
    <div class="toolbar">
      <input class="search" v-model="filter.q" placeholder="搜索标题 / 摘要 / 负责人"
             @keyup.enter="load" />
      <select style="width:auto" v-model="filter.status" @change="load">
        <option value="">全部状态</option>
        <option v-for="[k, v] in statusOptions" :key="k" :value="k">{{ v.label }}</option>
      </select>
      <button @click="load">查询</button>
      <span class="spacer"></span>
      <button class="primary" @click="showCreate = true">+ 新建活动</button>
    </div>

    <div class="card">
      <div v-if="loading" class="empty">加载中…</div>
      <div v-else-if="!events.length" class="empty">暂无活动，点击右上角「新建活动」开始。</div>
      <table v-else>
        <thead>
          <tr>
            <th>标题</th><th>状态</th><th>负责人</th>
            <th>场次</th><th>报名</th><th>审阅</th><th>更新时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in events" :key="e.id" style="cursor:pointer"
              @click="router.push(`/events/${e.id}`)">
            <td>
              <strong>{{ e.title }}</strong>
              <div class="tiny muted" v-if="e.summary">{{ e.summary }}</div>
            </td>
            <td><StatusBadge :map="EVENT_STATUS" :value="e.status" /></td>
            <td>{{ e.owner || '—' }}</td>
            <td>{{ e.session_count }}</td>
            <td>{{ e.registration_count }}</td>
            <td>{{ e.review_count }}</td>
            <td class="tiny muted">{{ fmt(e.updated_at) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- create modal -->
    <div v-if="showCreate" class="modal-mask" @click.self="showCreate = false">
      <div class="modal">
        <h2>新建活动</h2>
        <label class="field">
          <span>活动标题 *</span>
          <input v-model="draft.title" placeholder="例如：秋季技术开放日" />
        </label>
        <label class="field">
          <span>负责人</span>
          <input v-model="draft.owner" placeholder="负责人 / 组织方" />
        </label>
        <label class="field">
          <span>摘要</span>
          <textarea v-model="draft.summary" placeholder="活动简介"></textarea>
        </label>
        <div class="inline" style="justify-content:flex-end">
          <button @click="showCreate = false">取消</button>
          <button class="primary" @click="submitCreate">创建</button>
        </div>
      </div>
    </div>
  </div>
</template>

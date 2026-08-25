<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { EVENT_STATUS, SESSION_STATUS, MATERIAL_KIND, label } from '../labels'
import SessionEditor from '../components/SessionEditor.vue'
import RegistrationPanel from '../components/RegistrationPanel.vue'
import ReviewPanel from '../components/ReviewPanel.vue'
import HistoryDrawer from '../components/HistoryDrawer.vue'

const props = defineProps({ id: { type: String, required: true } })
const eventId = Number(props.id)

const ev = ref(null)
const error = ref('')
const editMode = ref(false)
const editForm = ref({})
const editError = ref('')

const showSessionEditor = ref(false)
const editingSession = ref(null)
const regSession = ref(null)
const reviewSession = ref(null)
const showHistory = ref(false)

const materialForm = ref({ title: '', kind: 'link', url: '', content: '', uploader: '' })
const materialError = ref('')
const materialSaving = ref(false)

async function load() {
  error.value = ''
  try {
    ev.value = await api.getEvent(eventId)
  } catch (e) {
    error.value = e.message
  }
}

function startEdit() {
  editForm.value = {
    title: ev.value.title, owner: ev.value.owner,
    location: ev.value.location, description: ev.value.description,
  }
  editError.value = ''
  editMode.value = true
}

async function saveEdit() {
  editError.value = ''
  if (!editForm.value.title.trim()) {
    editError.value = '标题不能为空'
    return
  }
  try {
    await api.updateEvent(eventId, editForm.value)
    editMode.value = false
    await load()
  } catch (e) {
    editError.value = e.message
  }
}

async function setEventStatus(status) {
  try {
    await api.setEventStatus(eventId, status)
    await load()
  } catch (e) {
    error.value = e.message
  }
}

function openCreateSession() {
  editingSession.value = null
  showSessionEditor.value = true
}
function openEditSession(s) {
  editingSession.value = s
  showSessionEditor.value = true
}

async function setSessionStatus(s, status) {
  try {
    await api.setSessionStatus(s.id, status)
    await load()
  } catch (e) {
    error.value = e.message
  }
}

async function addMaterial() {
  materialError.value = ''
  if (!materialForm.value.title.trim()) {
    materialError.value = '请填写素材标题'
    return
  }
  materialSaving.value = true
  try {
    await api.createMaterial(eventId, materialForm.value)
    materialForm.value = { title: '', kind: 'link', url: '', content: '', uploader: '' }
    await load()
  } catch (e) {
    materialError.value = e.message
  } finally {
    materialSaving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-if="error && !ev" class="card"><div class="error-tip">{{ error }}</div></div>
  <div v-else-if="ev" class="detail-grid">
    <div class="col-main">
      <!-- 活动信息 -->
      <div class="card">
        <div class="row" style="margin-bottom:10px">
          <h2 style="margin:0; font-size:18px" class="grow">{{ ev.title }}</h2>
          <span class="badge" :class="ev.status">{{ label(EVENT_STATUS, ev.status) }}</span>
        </div>
        <template v-if="!editMode">
          <p v-if="ev.description" style="margin:0 0 10px">{{ ev.description }}</p>
          <div class="muted" style="margin-bottom:12px">
            负责人：{{ ev.owner || '-' }} ｜ 地点：{{ ev.location || '-' }} ｜ 创建：{{ ev.created_at }}
          </div>
          <div class="row" style="flex-wrap:wrap">
            <button class="small" @click="startEdit">编辑信息</button>
            <button v-if="ev.status === 'draft'" class="small primary" @click="setEventStatus('published')">发布</button>
            <button v-if="ev.status === 'published'" class="small" @click="setEventStatus('draft')">退回草稿</button>
            <button v-if="ev.status !== 'archived'" class="small" @click="setEventStatus('archived')">归档</button>
            <button v-if="ev.status === 'archived'" class="small" @click="setEventStatus('published')">取消归档</button>
            <div class="grow"></div>
            <button class="small" @click="showHistory = true">历史记录</button>
          </div>
        </template>
        <template v-else>
          <label class="field"><span>标题 *</span><input v-model="editForm.title" /></label>
          <div class="row">
            <label class="field grow"><span>负责人</span><input v-model="editForm.owner" /></label>
            <label class="field grow"><span>地点</span><input v-model="editForm.location" /></label>
          </div>
          <label class="field"><span>描述</span><textarea v-model="editForm.description"></textarea></label>
          <div v-if="editError" class="error-tip">{{ editError }}</div>
          <div class="modal-actions">
            <button class="small" @click="editMode = false">取消</button>
            <button class="small primary" @click="saveEdit">保存</button>
          </div>
        </template>
        <div v-if="error" class="error-tip" style="margin-top:8px">{{ error }}</div>
      </div>

      <!-- 场次 -->
      <div class="card">
        <div class="card-title">
          场次安排（{{ ev.sessions.length }}）
          <div class="grow"></div>
          <button class="small primary" @click="openCreateSession">新增场次</button>
        </div>
        <div v-if="ev.sessions.length === 0" class="empty">还没有场次，点击「新增场次」</div>
        <table v-else class="list">
          <thead>
            <tr><th>名称</th><th>时间</th><th>地点</th><th>容量</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="s in ev.sessions" :key="s.id">
              <td>{{ s.name }}</td>
              <td class="muted">{{ s.start_time || '-' }}<span v-if="s.end_time"> ~ {{ s.end_time }}</span></td>
              <td>{{ s.location || '-' }}</td>
              <td>{{ s.capacity || '不限' }}</td>
              <td><span class="badge" :class="s.status">{{ label(SESSION_STATUS, s.status) }}</span></td>
              <td>
                <div class="row" style="gap:6px; flex-wrap:wrap">
                  <button class="small" @click="openEditSession(s)">编辑</button>
                  <button v-if="s.status === 'scheduled'" class="small" @click="setSessionStatus(s, 'open')">开放报名</button>
                  <button v-if="s.status === 'open'" class="small" @click="setSessionStatus(s, 'finished')">结束</button>
                  <button v-if="s.status !== 'cancelled'" class="small" @click="setSessionStatus(s, 'cancelled')">取消</button>
                  <button class="small" @click="regSession = s">报名</button>
                  <button class="small" @click="reviewSession = s">审阅</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 素材 -->
      <div class="card">
        <div class="card-title">活动素材（{{ ev.materials.length }}）</div>
        <div class="row" style="flex-wrap:wrap; margin-bottom:10px">
          <input v-model="materialForm.title" placeholder="素材标题 *" style="width:180px" />
          <select v-model="materialForm.kind" style="width:90px">
            <option v-for="(v, k) in MATERIAL_KIND" :key="k" :value="k">{{ v }}</option>
          </select>
          <input v-if="materialForm.kind !== 'text'" v-model="materialForm.url" placeholder="链接 / 文件路径" class="grow" />
          <input v-else v-model="materialForm.content" placeholder="文本内容" class="grow" />
          <input v-model="materialForm.uploader" placeholder="登记人" style="width:110px" />
          <button class="small primary" :disabled="materialSaving" @click="addMaterial">登记素材</button>
        </div>
        <div v-if="materialError" class="error-tip">{{ materialError }}</div>
        <div v-if="ev.materials.length === 0" class="empty">暂无素材</div>
        <table v-else class="list">
          <thead><tr><th>标题</th><th>类型</th><th>内容</th><th>登记人</th><th>时间</th></tr></thead>
          <tbody>
            <tr v-for="m in ev.materials" :key="m.id">
              <td>{{ m.title }}</td>
              <td><span class="badge">{{ label(MATERIAL_KIND, m.kind) }}</span></td>
              <td>
                <a v-if="m.url && m.kind === 'link'" class="link" :href="m.url" target="_blank" rel="noopener">{{ m.url }}</a>
                <span v-else>{{ m.url || m.content || '-' }}</span>
              </td>
              <td>{{ m.uploader || '-' }}</td>
              <td class="muted">{{ m.created_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 审阅侧栏 -->
    <div class="col-side">
      <div class="card">
        <ReviewPanel target-type="event" :target-id="eventId" title="活动审阅" @reviewed="load" />
      </div>
    </div>

    <!-- 弹层 -->
    <SessionEditor
      v-if="showSessionEditor"
      :session="editingSession"
      :event-id="eventId"
      @close="showSessionEditor = false"
      @saved="load"
    />
    <RegistrationPanel
      v-if="regSession"
      :session="regSession"
      @close="regSession = null"
      @changed="load"
    />
    <div v-if="reviewSession" class="drawer-wrap">
      <div class="drawer-mask" @click="reviewSession = null"></div>
      <div class="drawer">
        <div class="drawer-head">
          <h3>场次审阅 · {{ reviewSession.name }}</h3>
          <button class="close-x" @click="reviewSession = null">✕</button>
        </div>
        <div class="drawer-body">
          <ReviewPanel
            target-type="session"
            :target-id="reviewSession.id"
            title="场次审阅意见"
            @reviewed="load"
          />
        </div>
      </div>
    </div>
    <HistoryDrawer v-if="showHistory" :event-id="eventId" @close="showHistory = false" />
  </div>
</template>

<style scoped>
.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: 16px;
  align-items: start;
}
@media (max-width: 960px) {
  .detail-grid { grid-template-columns: 1fr; }
}
.col-side { position: sticky; top: 68px; }
</style>

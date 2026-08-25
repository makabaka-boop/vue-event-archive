<script setup>
import { onMounted, ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  api, STATUS_LABELS, MATERIAL_KIND_LABELS,
  EVENT_TRANSITIONS, SESSION_TRANSITIONS, REGISTRATION_TRANSITIONS
} from '../api.js'
import { toast } from '../toast.js'
import EventEditDialog from '../components/EventEditDialog.vue'
import SessionEditDialog from '../components/SessionEditDialog.vue'
import RegistrationDialog from '../components/RegistrationDialog.vue'
import MaterialDialog from '../components/MaterialDialog.vue'
import ReviewSidebar from '../components/ReviewSidebar.vue'
import HistoryDrawer from '../components/HistoryDrawer.vue'

const props = defineProps({ id: String })
const router = useRouter()
const eventId = computed(() => Number(props.id))

const detail = ref({ event: null, sessions: [], registrations: [], materials: [], reviews: [] })
const loading = ref(true)
const tab = ref('sessions')

const showEventEdit = ref(false)
const showSessionEdit = ref(false)
const showReg = ref(false)
const showMaterial = ref(false)
const showHistory = ref(false)
const editingSession = ref(null)
const busy = ref(false)

async function load() {
  loading.value = true
  try {
    detail.value = await api.get(`/events/${eventId.value}`)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

onMounted(load)

const eventActions = computed(() =>
  detail.value.event ? EVENT_TRANSITIONS[detail.value.event.status] || [] : []
)

async function changeEventStatus(target) {
  if (target === 'archived' && !window.confirm('归档后活动将进入只读归档状态（可重新发布），确认归档？')) return
  busy.value = true
  try {
    await api.patch(`/events/${eventId.value}/status`, { status: target })
    toast('活动状态已更新')
    await load()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

function openSessionCreate() {
  editingSession.value = null
  showSessionEdit.value = true
}
function openSessionEdit(s) {
  editingSession.value = s
  showSessionEdit.value = true
}

async function changeSessionStatus(s, target) {
  if (target === 'cancelled' && !window.confirm(`确认取消场次「${s.name}」？`)) return
  busy.value = true
  try {
    await api.patch(`/sessions/${s.id}/status`, { status: target })
    toast('场次状态已更新')
    await load()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

async function changeRegStatus(r, target) {
  const map = { rejected: '谢绝', cancelled: '取消' }
  if (map[target] && !window.confirm(`确认${map[target]}「${r.name}」的报名？`)) return
  busy.value = true
  try {
    await api.patch(`/registrations/${r.id}/status`, { status: target })
    toast('报名状态已更新')
    await load()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

const tabs = [
  { key: 'sessions', label: '场次安排' },
  { key: 'registrations', label: '报名管理' },
  { key: 'materials', label: '素材区域' }
]
</script>

<template>
  <div v-if="loading">
    <div class="empty">加载中…</div>
  </div>
  <div v-else-if="!detail.event">
    <div class="empty">活动不存在或已删除</div>
  </div>
  <div v-else>
    <div style="margin-bottom:14px">
      <a @click.prevent="router.push('/events')" href="#" style="font-size:13px">← 返回活动列表</a>
    </div>

    <div class="panel" style="margin-bottom:16px">
      <div class="panel-b" style="display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap">
        <div>
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px">
            <h1 style="margin:0;font-size:19px">{{ detail.event.title }}</h1>
            <span class="badge" :class="`badge-event-${detail.event.status}`">
              {{ STATUS_LABELS.event[detail.event.status] }}
            </span>
          </div>
          <div style="color:var(--text-2);font-size:13px;display:flex;gap:18px;flex-wrap:wrap">
            <span>负责人：{{ detail.event.owner || '—' }}</span>
            <span>地点：{{ detail.event.location || '—' }}</span>
            <span>创建：{{ detail.event.created_at }}</span>
            <span>最近更新：{{ detail.event.updated_at }}</span>
          </div>
          <div v-if="detail.event.description" style="margin-top:10px;color:#374151;font-size:13px;max-width:680px">
            {{ detail.event.description }}
          </div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn" @click="showEventEdit = true">编辑资料</button>
          <button class="btn" @click="showHistory = true">历史记录</button>
          <button
            v-for="act in eventActions"
            :key="act.status"
            class="btn"
            :class="{ primary: act.status === 'published', danger: act.status === 'archived' }"
            :disabled="busy"
            @click="changeEventStatus(act.status)"
          >{{ act.label }}</button>
        </div>
      </div>
    </div>

    <div class="two-col detail-grid">
      <div>
        <div class="panel">
          <div class="panel-h">
            <div class="filter-tabs" style="border:none;padding:0">
              <button
                v-for="t in tabs"
                :key="t.key"
                :class="{ active: tab === t.key }"
                @click="tab = t.key"
              >
                {{ t.label }}
                <span v-if="t.key === 'sessions'">（{{ detail.sessions.length }}）</span>
                <span v-else-if="t.key === 'registrations'">（{{ detail.registrations.length }}）</span>
                <span v-else>（{{ detail.materials.length }}）</span>
              </button>
            </div>
            <button v-if="tab === 'sessions'" class="btn primary sm" @click="openSessionCreate">＋ 新增场次</button>
            <button v-else-if="tab === 'registrations'" class="btn primary sm" @click="showReg = true">＋ 报名登记</button>
            <button v-else class="btn primary sm" @click="showMaterial = true">＋ 登记素材</button>
          </div>

          <!-- 场次安排 -->
          <div v-show="tab === 'sessions'" class="panel-b">
            <div v-if="!detail.sessions.length" class="empty">还没有场次，点击「新增场次」安排活动时间</div>
            <div
              v-for="s in detail.sessions"
              :key="s.id"
              style="border:1px solid var(--border);border-radius:10px;padding:13px 16px;margin-bottom:12px"
            >
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
                <div style="font-weight:600">{{ s.name }}
                  <span class="badge" :class="`badge-session-${s.status}`" style="margin-left:8px">
                    {{ STATUS_LABELS.session[s.status] }}
                  </span>
                </div>
                <div style="display:flex;gap:6px">
                  <button class="btn sm" @click="openSessionEdit(s)">编辑</button>
                  <button
                    v-for="act in SESSION_TRANSITIONS[s.status] || []"
                    :key="act.status"
                    class="btn sm"
                    :class="{ danger: act.status === 'cancelled' }"
                    :disabled="busy"
                    @click="changeSessionStatus(s, act.status)"
                  >{{ act.label }}</button>
                </div>
              </div>
              <div style="color:var(--text-2);font-size:13px;margin-top:7px;display:flex;gap:18px;flex-wrap:wrap">
                <span>时间：{{ s.start_time || '未定' }}<template v-if="s.end_time"> ~ {{ s.end_time }}</template></span>
                <span>地点：{{ s.location || '—' }}</span>
                <span>报名：{{ s.confirmed_count }} 确认 / {{ s.registration_count }} 总计<template v-if="s.capacity"> · 上限 {{ s.capacity }} 人</template></span>
              </div>
            </div>
          </div>

          <!-- 报名管理 -->
          <div v-show="tab === 'registrations'" class="panel-b" style="padding:0">
            <div v-if="!detail.registrations.length" class="empty">还没有报名记录，点击「报名登记」录入</div>
            <table v-else class="list">
              <thead>
                <tr>
                  <th>报名人</th>
                  <th>联系方式</th>
                  <th>单位</th>
                  <th>报名场次</th>
                  <th>状态</th>
                  <th>报名时间</th>
                  <th style="text-align:right">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in detail.registrations" :key="r.id">
                  <td style="font-weight:500">{{ r.name }}<div v-if="r.note" style="font-size:12px;color:var(--text-3);font-weight:400">{{ r.note }}</div></td>
                  <td>{{ r.contact || '—' }}</td>
                  <td>{{ r.org || '—' }}</td>
                  <td>{{ r.session_name || '活动整体' }}</td>
                  <td><span class="badge" :class="`badge-registration-${r.status}`">{{ STATUS_LABELS.registration[r.status] }}</span></td>
                  <td style="color:var(--text-2);white-space:nowrap">{{ r.created_at }}</td>
                  <td style="text-align:right;white-space:nowrap">
                    <button
                      v-for="act in REGISTRATION_TRANSITIONS[r.status] || []"
                      :key="act.status"
                      class="btn sm"
                      :class="{ danger: act.status === 'rejected' || act.status === 'cancelled' }"
                      :disabled="busy"
                      @click="changeRegStatus(r, act.status)"
                    >{{ act.label }}</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 素材区域 -->
          <div v-show="tab === 'materials'" class="panel-b">
            <div v-if="!detail.materials.length" class="empty">还没有登记素材</div>
            <div v-else style="display:grid;grid-template-columns:repeat(2,1fr);gap:12px">
              <div
                v-for="m in detail.materials"
                :key="m.id"
                style="border:1px solid var(--border);border-radius:10px;padding:12px 14px"
              >
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                  <span class="tag" style="background:var(--primary-weak);color:var(--primary)">{{ MATERIAL_KIND_LABELS[m.kind] }}</span>
                  <span style="font-size:12px;color:var(--text-3)">{{ m.created_at }}</span>
                </div>
                <div style="font-weight:600;margin:7px 0 3px">{{ m.title }}</div>
                <div v-if="m.url" style="font-size:12.5px;margin-bottom:4px">
                  <a :href="m.url" target="_blank" rel="noopener">打开链接 ↗</a>
                </div>
                <div v-if="m.note" style="font-size:12.5px;color:var(--text-2)">{{ m.note }}</div>
                <div v-if="m.session_name" style="font-size:12px;color:var(--text-3);margin-top:6px">关联场次：{{ m.session_name }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <ReviewSidebar
        :event-id="eventId"
        :reviews="detail.reviews"
        :sessions="detail.sessions"
        @saved="load"
      />
    </div>

    <EventEditDialog :show="showEventEdit" :event="detail.event" @close="showEventEdit = false" @saved="load" />
    <SessionEditDialog
      :show="showSessionEdit"
      :event-id="eventId"
      :session="editingSession"
      @close="showSessionEdit = false"
      @saved="load"
    />
    <RegistrationDialog
      :show="showReg"
      :event-id="eventId"
      :sessions="detail.sessions"
      @close="showReg = false"
      @saved="load"
    />
    <MaterialDialog
      :show="showMaterial"
      :event-id="eventId"
      :sessions="detail.sessions"
      @close="showMaterial = false"
      @saved="load"
    />
    <HistoryDrawer :show="showHistory" :event-id="eventId" @close="showHistory = false" />
  </div>
</template>

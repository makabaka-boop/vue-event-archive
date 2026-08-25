<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, STATUS_LABELS } from '../api.js'
import { toast } from '../toast.js'
import EventEditDialog from '../components/EventEditDialog.vue'

const router = useRouter()
const data = ref({ stats: {}, recent_events: [], pending_registrations: [], latest_history: [] })
const loading = ref(true)
const showCreate = ref(false)

async function load() {
  loading.value = true
  try {
    data.value = await api.get('/workbench')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function onSaved() {
  await load()
  const list = await api.get('/events?status=draft')
  const newest = list.items[0]
  if (newest) router.push(`/events/${newest.id}`)
}

const stats = [
  { key: 'events_total', lbl: '活动总数', accent: true },
  { key: 'events_draft', lbl: '草稿活动' },
  { key: 'events_published', lbl: '已发布' },
  { key: 'events_archived', lbl: '已归档' },
  { key: 'registrations_pending', lbl: '待确认报名' },
  { key: 'sessions_scheduled', lbl: '待进行场次' }
]
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>工作台</h1>
        <div class="sub">活动创建、场次安排、报名确认、素材收集与审阅留痕，都从这里开始</div>
      </div>
      <button class="btn primary" @click="showCreate = true">＋ 新建活动</button>
    </div>

    <div class="stat-grid">
      <div v-for="s in stats" :key="s.key" class="stat-card" :class="{ accent: s.accent }">
        <div class="num">{{ data.stats[s.key] ?? 0 }}</div>
        <div class="lbl">{{ s.lbl }}</div>
      </div>
    </div>

    <div class="two-col">
      <div class="panel">
        <div class="panel-h">
          <span>最近活动</span>
          <router-link to="/events" class="btn ghost sm">全部活动 →</router-link>
        </div>
        <div class="panel-b" style="padding:0">
          <div v-if="loading" class="empty">加载中…</div>
          <div v-else-if="!data.recent_events.length" class="empty">还没有活动，点击右上角「新建活动」开始</div>
          <table v-else class="list">
            <tbody>
              <tr
                v-for="ev in data.recent_events"
                :key="ev.id"
                class="clickable"
                @click="router.push(`/events/${ev.id}`)"
              >
                <td style="font-weight:500">{{ ev.title }}</td>
                <td style="width:90px"><span class="badge" :class="`badge-event-${ev.status}`">{{ STATUS_LABELS.event[ev.status] }}</span></td>
                <td style="width:210px;color:var(--text-2)">更新于 {{ ev.updated_at }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <div class="panel" style="margin-bottom:16px">
          <div class="panel-h"><span>待确认报名</span></div>
          <div class="panel-b" style="padding:0">
            <div v-if="!data.pending_registrations.length" class="empty">没有待处理的报名</div>
            <table v-else class="list">
              <tbody>
                <tr
                  v-for="r in data.pending_registrations"
                  :key="r.id"
                  class="clickable"
                  @click="router.push(`/events/${r.event_id}`)"
                >
                  <td>
                    <div style="font-weight:500">{{ r.name }}</div>
                    <div style="font-size:12px;color:var(--text-2)">{{ r.event_title }} · {{ r.session_name || '活动整体' }}</div>
                  </td>
                  <td style="width:70px;text-align:right">
                    <span class="badge badge-registration-pending">待确认</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-h"><span>最新动态</span></div>
          <div class="panel-b">
            <div v-if="!data.latest_history.length" class="empty">暂无动态</div>
            <ul v-else style="list-style:none;margin:0;padding:0;max-height:260px;overflow-y:auto">
              <li v-for="h in data.latest_history" :key="h.id" style="padding:7px 0;border-bottom:1px dashed #eee;font-size:12.5px">
                <div>{{ h.summary }}</div>
                <div style="color:var(--text-3);font-size:12px;margin-top:2px">{{ h.created_at }} · {{ h.actor }}</div>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <EventEditDialog :show="showCreate" @close="showCreate = false" @saved="onSaved" />
  </div>
</template>

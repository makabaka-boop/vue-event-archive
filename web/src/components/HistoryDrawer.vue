<script setup>
import { ref, watch } from 'vue'
import { api } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ show: Boolean, eventId: Number })
const emit = defineEmits(['close'])

const items = ref([])
const loading = ref(false)
const filter = ref('')
const expanded = ref({})

const filters = [
  { value: '', label: '全部' },
  { value: 'event', label: '活动' },
  { value: 'session', label: '场次' },
  { value: 'registration', label: '报名' },
  { value: 'material', label: '素材' },
  { value: 'review', label: '审阅' }
]
const entityLabels = { event: '活动', session: '场次', registration: '报名', material: '素材', review: '审阅' }
const actionLabels = { create: '新建', update: '修改', status_change: '状态变更' }

async function load() {
  loading.value = true
  try {
    const res = await api.get(`/events/${props.eventId}/history${filter.value ? `?entity_type=${filter.value}` : ''}`)
    items.value = res.items
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

watch(
  () => props.show,
  (val) => {
    if (val) {
      filter.value = ''
      expanded.value = {}
      load()
    }
  }
)
watch(filter, load)

function toggle(id) {
  expanded.value[id] = !expanded.value[id]
}
</script>

<template>
  <transition name="fade">
    <div v-if="show" class="overlay" style="justify-content:flex-start" @click.self="emit('close')">
      <transition name="drawer" appear>
        <div v-if="show" style="width:560px;max-width:92vw;height:100%;background:#fff;display:flex;flex-direction:column;box-shadow:-8px 0 30px rgba(0,0,0,.15)">
          <div class="modal-h">
            <span>历史记录与版本快照</span>
            <button class="btn ghost sm" @click="emit('close')">✕ 关闭</button>
          </div>
          <div style="padding:12px 18px;border-bottom:1px solid var(--border);display:flex;gap:6px;flex-wrap:wrap">
            <button
              v-for="f in filters"
              :key="f.value"
              class="btn sm"
              :class="{ primary: filter === f.value }"
              @click="filter = f.value"
            >{{ f.label }}</button>
          </div>
          <div style="flex:1;overflow-y:auto;padding:16px 18px">
            <div v-if="loading" class="empty">加载中…</div>
            <div v-else-if="!items.length" class="empty">暂无历史记录</div>
            <ul v-else style="list-style:none;margin:0;padding:0">
              <li v-for="h in items" :key="h.id" style="position:relative;padding:0 0 18px 22px;border-left:2px solid #e5e7eb;margin-left:6px">
                <span style="position:absolute;left:-7px;top:4px;width:12px;height:12px;border-radius:50%;background:var(--primary);border:2px solid #fff;box-shadow:0 0 0 2px #c7d2fe"></span>
                <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                  <span class="tag">{{ entityLabels[h.entity_type] }}</span>
                  <span class="tag" style="background:var(--primary-weak);color:var(--primary)">{{ actionLabels[h.action] || h.action }}</span>
                  <span style="font-size:12px;color:var(--text-3)">{{ h.created_at }} · {{ h.actor }}</span>
                </div>
                <div style="margin-top:5px">{{ h.summary }}</div>
                <button class="btn ghost sm" style="padding:0;margin-top:4px" @click="toggle(h.id)">
                  {{ expanded[h.id] ? '收起快照 ▾' : '查看版本快照 ▸' }}
                </button>
                <pre v-if="expanded[h.id]" style="background:#f8f9fc;border:1px solid var(--border);border-radius:8px;padding:10px;font-size:12px;overflow-x:auto;margin:6px 0 0;color:#374151">{{ JSON.stringify(h.snapshot, null, 2) }}</pre>
              </li>
            </ul>
          </div>
        </div>
      </transition>
    </div>
  </transition>
</template>

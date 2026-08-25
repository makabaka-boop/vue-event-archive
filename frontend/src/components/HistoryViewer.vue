<script setup>
import { ref, watch } from 'vue'
import { api } from '../api.js'
import { EVENT_STATUS, SESSION_STATUS, REG_STATUS, fmt } from '../constants.js'

const props = defineProps({
  event: { type: Object, required: true },
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'error'])

const selected = ref(null)   // loaded snapshot detail

// Refresh selection when reopened; default to nothing selected.
watch(() => props.open, (v) => { if (v) selected.value = null })

async function view(v) {
  try {
    selected.value = await api.getVersion(v.id)
  } catch (e) { emit('error', e.message) }
}
</script>

<template>
  <div v-if="open" class="modal-mask" @click.self="emit('close')">
    <div class="modal" style="width:820px">
      <div class="inline">
        <h2 style="margin:0">历史记录 · {{ event.title }}</h2>
        <span class="spacer"></span>
        <button class="small" @click="emit('close')">关闭</button>
      </div>

      <div class="row" style="margin-top:14px">
        <!-- timeline -->
        <div class="col" style="max-width:320px">
          <h3>变更时间线</h3>
          <ul class="timeline">
            <li v-for="v in event.versions" :key="v.id">
              <div class="inline">
                <strong class="tiny">{{ v.summary }}</strong>
              </div>
              <div class="t-time">{{ fmt(v.created_at) }}</div>
              <button class="small" style="margin-top:4px" @click="view(v)">查看快照</button>
            </li>
          </ul>
        </div>

        <!-- snapshot -->
        <div class="col">
          <h3>快照详情</h3>
          <div v-if="!selected" class="empty tiny">选择左侧任一记录查看当时的活动状态。</div>
          <div v-else class="stack">
            <div class="tiny muted">{{ selected.summary }} · {{ fmt(selected.created_at) }}</div>
            <div class="card" style="background:#fafafa">
              <div><strong>{{ selected.snapshot.title }}</strong>
                <span class="badge" style="margin-left:6px"
                      :style="{ background: EVENT_STATUS[selected.snapshot.status]?.color }">
                  {{ EVENT_STATUS[selected.snapshot.status]?.label || selected.snapshot.status }}
                </span>
              </div>
              <div class="tiny muted" v-if="selected.snapshot.summary">{{ selected.snapshot.summary }}</div>

              <h3 style="margin-top:12px">场次（{{ selected.snapshot.sessions.length }}）</h3>
              <div v-for="s in selected.snapshot.sessions" :key="s.id" class="tiny">
                · {{ s.name }} —
                {{ SESSION_STATUS[s.status]?.label || s.status }}
                <span v-if="s.start_time">（{{ s.start_time }}）</span>
              </div>

              <h3 style="margin-top:12px">报名（{{ selected.snapshot.registrations.length }}）</h3>
              <div v-for="r in selected.snapshot.registrations" :key="r.id" class="tiny">
                · {{ r.applicant }} — {{ REG_STATUS[r.status]?.label || r.status }}
              </div>

              <h3 style="margin-top:12px">素材（{{ selected.snapshot.materials.length }}） ·
                审阅（{{ selected.snapshot.reviews.length }}）</h3>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

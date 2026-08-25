<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api, STATUS_LABELS } from '../api.js'
import { toast } from '../toast.js'
import EventEditDialog from '../components/EventEditDialog.vue'

const router = useRouter()
const items = ref([])
const loading = ref(true)
const keyword = ref('')
const status = ref('')
const showCreate = ref(false)

const tabs = [
  { value: '', label: '全部' },
  { value: 'draft', label: '草稿' },
  { value: 'published', label: '已发布' },
  { value: 'archived', label: '已归档' }
]

async function load() {
  loading.value = true
  try {
    const q = keyword.value.trim()
    const res = await api.get(`/events?${status.value ? `status=${status.value}` : ''}${q ? `&q=${encodeURIComponent(q)}` : ''}`)
    items.value = res.items
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

let searchTimer = null
watch(keyword, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(load, 250)
})
watch(status, load)
onMounted(load)

async function onSaved() {
  await load()
  toast('活动已创建')
}
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>活动列表</h1>
        <div class="sub">共 {{ items.length }} 个活动，可按状态筛选或按名称 / 负责人 / 地点搜索</div>
      </div>
      <button class="btn primary" @click="showCreate = true">＋ 新建活动</button>
    </div>

    <div style="display:flex;gap:12px;margin-bottom:16px;align-items:center">
      <div class="filter-tabs">
        <button
          v-for="t in tabs"
          :key="t.value"
          :class="{ active: status === t.value }"
          @click="status = t.value"
        >{{ t.label }}</button>
      </div>
      <input
        class="input"
        style="max-width:280px"
        v-model="keyword"
        placeholder="搜索名称 / 负责人 / 地点…"
      />
    </div>

    <div class="panel">
      <div class="panel-b" style="padding:0">
        <div v-if="loading" class="empty">加载中…</div>
        <div v-else-if="!items.length" class="empty">没有符合条件的活动</div>
        <table v-else class="list">
          <thead>
            <tr>
              <th>活动名称</th>
              <th>状态</th>
              <th>负责人</th>
              <th>地点</th>
              <th style="text-align:center">场次</th>
              <th style="text-align:center">报名</th>
              <th style="text-align:center">素材</th>
              <th style="text-align:center">审阅</th>
              <th>更新时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ev in items" :key="ev.id" class="clickable" @click="router.push(`/events/${ev.id}`)">
              <td style="font-weight:500">{{ ev.title }}</td>
              <td><span class="badge" :class="`badge-event-${ev.status}`">{{ STATUS_LABELS.event[ev.status] }}</span></td>
              <td>{{ ev.owner || '—' }}</td>
              <td>{{ ev.location || '—' }}</td>
              <td style="text-align:center">{{ ev.session_count }}</td>
              <td style="text-align:center">{{ ev.registration_count }}</td>
              <td style="text-align:center">{{ ev.material_count }}</td>
              <td style="text-align:center">{{ ev.review_count }}</td>
              <td style="color:var(--text-2);white-space:nowrap">{{ ev.updated_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <EventEditDialog :show="showCreate" @close="showCreate = false" @saved="onSaved" />
  </div>
</template>

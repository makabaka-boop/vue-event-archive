<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { EVENT_STATUS, label } from '../labels'

const router = useRouter()
const events = ref([])
const loading = ref(false)
const error = ref('')
const filterStatus = ref('')
const keyword = ref('')

const showCreate = ref(false)
const form = ref({ title: '', owner: '', location: '', description: '' })
const createError = ref('')
const saving = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    events.value = await api.listEvents({ status: filterStatus.value, keyword: keyword.value })
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function submitCreate() {
  createError.value = ''
  if (!form.value.title.trim()) {
    createError.value = '请填写活动标题'
    return
  }
  saving.value = true
  try {
    const ev = await api.createEvent(form.value)
    showCreate.value = false
    form.value = { title: '', owner: '', location: '', description: '' }
    router.push(`/events/${ev.id}`)
  } catch (e) {
    createError.value = e.message
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="toolbar">
      <input v-model="keyword" placeholder="搜索标题 / 描述" style="width:220px" @keyup.enter="load" />
      <select v-model="filterStatus" @change="load">
        <option value="">全部状态</option>
        <option v-for="(v, k) in EVENT_STATUS" :key="k" :value="k">{{ v }}</option>
      </select>
      <button @click="load">查询</button>
      <div class="grow"></div>
      <button class="primary" @click="showCreate = true">新建活动</button>
    </div>

    <div class="card">
      <div v-if="error" class="error-tip">{{ error }}</div>
      <div v-if="!loading && events.length === 0" class="empty">暂无活动，点击右上角「新建活动」开始</div>
      <table v-else class="list">
        <thead>
          <tr>
            <th>标题</th><th>负责人</th><th>地点</th><th>状态</th><th>更新时间</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="ev in events" :key="ev.id">
            <td>
              <router-link class="link" :to="`/events/${ev.id}`">{{ ev.title }}</router-link>
              <div v-if="ev.description" class="muted">{{ ev.description.slice(0, 40) }}</div>
            </td>
            <td>{{ ev.owner || '-' }}</td>
            <td>{{ ev.location || '-' }}</td>
            <td><span class="badge" :class="ev.status">{{ label(EVENT_STATUS, ev.status) }}</span></td>
            <td class="muted">{{ ev.updated_at }}</td>
            <td><router-link class="link" :to="`/events/${ev.id}`">进入</router-link></td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showCreate" class="overlay" @click.self="showCreate = false">
      <div class="modal">
        <h3>新建活动</h3>
        <label class="field"><span>标题 *</span><input v-model="form.title" placeholder="活动标题" /></label>
        <label class="field"><span>负责人</span><input v-model="form.owner" placeholder="负责人" /></label>
        <label class="field"><span>地点</span><input v-model="form.location" placeholder="活动地点" /></label>
        <label class="field"><span>描述</span><textarea v-model="form.description" placeholder="活动简介"></textarea></label>
        <div v-if="createError" class="error-tip">{{ createError }}</div>
        <div class="modal-actions">
          <button @click="showCreate = false">取消</button>
          <button class="primary" :disabled="saving" @click="submitCreate">创建（草稿）</button>
        </div>
      </div>
    </div>
  </div>
</template>

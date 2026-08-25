<script setup>
import { ref, watch } from 'vue'
import { api } from '../api'
import { REG_STATUS, label } from '../labels'

const props = defineProps({
  session: { type: Object, required: true },
})
const emit = defineEmits(['close', 'changed'])

const list = ref([])
const filter = ref('')
const error = ref('')
const form = ref({ name: '', contact: '', note: '' })
const formError = ref('')
const saving = ref(false)

async function load() {
  error.value = ''
  try {
    list.value = await api.listRegistrations(props.session.id, filter.value)
  } catch (e) {
    error.value = e.message
  }
}

async function submit() {
  formError.value = ''
  if (!form.value.name.trim()) {
    formError.value = '请填写报名人姓名'
    return
  }
  saving.value = true
  try {
    await api.createRegistration(props.session.id, form.value)
    form.value = { name: '', contact: '', note: '' }
    await load()
    emit('changed')
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

async function setStatus(r, status) {
  try {
    await api.setRegistrationStatus(r.id, status)
    await load()
    emit('changed')
  } catch (e) {
    error.value = e.message
  }
}

watch(() => props.session.id, load, { immediate: true })
</script>

<template>
  <div class="drawer-wrap">
    <div class="drawer-mask" @click="emit('close')"></div>
    <div class="drawer">
      <div class="drawer-head">
        <h3>报名管理 · {{ session.name }}</h3>
        <button class="close-x" @click="emit('close')">✕</button>
      </div>
      <div class="drawer-body">
        <div class="card" style="padding:12px 14px">
          <div class="card-title">登记报名</div>
          <div class="row">
            <input v-model="form.name" placeholder="姓名 *" class="grow" />
            <input v-model="form.contact" placeholder="联系方式" class="grow" />
          </div>
          <div style="height:8px"></div>
          <input v-model="form.note" placeholder="备注（饮食偏好、随行人数等）" />
          <div class="row" style="margin-top:10px; justify-content:flex-end">
            <span v-if="formError" class="error-tip" style="margin:0 auto 0 0">{{ formError }}</span>
            <button class="primary small" :disabled="saving" @click="submit">提交报名</button>
          </div>
        </div>

        <div class="row" style="margin-bottom:10px">
          <select v-model="filter" style="width:130px" @change="load">
            <option value="">全部状态</option>
            <option v-for="(v, k) in REG_STATUS" :key="k" :value="k">{{ v }}</option>
          </select>
          <span class="muted">共 {{ list.length }} 条</span>
        </div>
        <div v-if="error" class="error-tip">{{ error }}</div>
        <div v-if="list.length === 0" class="empty">暂无报名记录</div>
        <table v-else class="list">
          <thead>
            <tr><th>姓名</th><th>联系方式</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="r in list" :key="r.id">
              <td>
                {{ r.name }}
                <div v-if="r.note" class="muted">{{ r.note }}</div>
              </td>
              <td>{{ r.contact || '-' }}</td>
              <td><span class="badge" :class="r.status">{{ label(REG_STATUS, r.status) }}</span></td>
              <td>
                <button v-if="r.status === 'pending'" class="small" @click="setStatus(r, 'confirmed')">确认</button>
                <button v-if="r.status !== 'cancelled'" class="small" @click="setStatus(r, 'cancelled')">取消</button>
                <button v-if="r.status === 'cancelled'" class="small" @click="setStatus(r, 'pending')">恢复</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

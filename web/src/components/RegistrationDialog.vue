<script setup>
import { reactive, ref, watch } from 'vue'
import { api } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ show: Boolean, eventId: Number, sessions: Array })
const emit = defineEmits(['close', 'saved'])

const form = reactive({ name: '', contact: '', org: '', session_id: '', note: '' })
const saving = ref(false)

watch(
  () => props.show,
  (val) => {
    if (val) {
      form.name = ''
      form.contact = ''
      form.org = ''
      form.session_id = ''
      form.note = ''
    }
  }
)

async function submit() {
  if (!form.name.trim()) {
    toast('请填写报名人姓名', 'error')
    return
  }
  saving.value = true
  try {
    await api.post(`/events/${props.eventId}/registrations`, {
      name: form.name.trim(),
      contact: form.contact.trim(),
      org: form.org.trim(),
      session_id: form.session_id || null,
      note: form.note.trim()
    })
    toast('报名已提交，状态：待确认')
    emit('saved')
    emit('close')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <transition name="fade">
    <div v-if="show" class="overlay" @click.self="emit('close')">
      <div class="modal">
        <div class="modal-h">
          <span>报名登记</span>
          <button class="btn ghost sm" @click="emit('close')">✕</button>
        </div>
        <div class="modal-b">
          <div class="field">
            <label>报名人姓名 *</label>
            <input class="input" v-model="form.name" placeholder="请输入姓名" />
          </div>
          <div class="field" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div>
              <label>联系方式</label>
              <input class="input" v-model="form.contact" placeholder="手机 / 邮箱" />
            </div>
            <div>
              <label>单位 / 组织</label>
              <input class="input" v-model="form.org" placeholder="选填" />
            </div>
          </div>
          <div class="field">
            <label>报名场次</label>
            <select class="select" v-model="form.session_id">
              <option value="">活动整体（不指定场次）</option>
              <option v-for="s in sessions" :key="s.id" :value="s.id">
                {{ s.name }}<template v-if="s.status !== 'scheduled'">（{{ { finished: '已结束', cancelled: '已取消' }[s.status] }}）</template>
              </option>
            </select>
          </div>
          <div class="field">
            <label>备注</label>
            <textarea class="textarea" v-model="form.note" placeholder="特殊需求、同行人数等"></textarea>
          </div>
        </div>
        <div class="modal-f">
          <button class="btn" @click="emit('close')">取消</button>
          <button class="btn primary" :disabled="saving" @click="submit">提交报名</button>
        </div>
      </div>
    </div>
  </transition>
</template>

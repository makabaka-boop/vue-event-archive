<script setup>
import { reactive, ref, watch } from 'vue'
import { api } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ show: Boolean, event: Object })
const emit = defineEmits(['close', 'saved'])

const form = reactive({ title: '', owner: '', location: '', description: '' })
const saving = ref(false)

watch(
  () => props.show,
  (val) => {
    if (val) {
      form.title = props.event?.title || ''
      form.owner = props.event?.owner || ''
      form.location = props.event?.location || ''
      form.description = props.event?.description || ''
    }
  }
)

async function submit() {
  if (!form.title.trim()) {
    toast('请填写活动名称', 'error')
    return
  }
  saving.value = true
  try {
    if (props.event) {
      await api.put(`/events/${props.event.id}`, { ...form })
      toast('活动资料已更新')
    } else {
      await api.post('/events', { ...form })
      toast('活动已创建（草稿状态）')
    }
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
          <span>{{ event ? '编辑活动资料' : '新建活动' }}</span>
          <button class="btn ghost sm" @click="emit('close')">✕</button>
        </div>
        <div class="modal-b">
          <div class="field">
            <label>活动名称 *</label>
            <input class="input" v-model="form.title" placeholder="例如：2026 秋季技术开放日" />
          </div>
          <div class="field" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div>
              <label>负责人</label>
              <input class="input" v-model="form.owner" placeholder="负责人姓名" />
            </div>
            <div>
              <label>活动地点</label>
              <input class="input" v-model="form.location" placeholder="例如：上海·国际会议中心" />
            </div>
          </div>
          <div class="field">
            <label>活动说明</label>
            <textarea class="textarea" v-model="form.description" placeholder="活动背景、目标、注意事项等"></textarea>
          </div>
        </div>
        <div class="modal-f">
          <button class="btn" @click="emit('close')">取消</button>
          <button class="btn primary" :disabled="saving" @click="submit">
            {{ event ? '保存修改' : '创建活动' }}
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>

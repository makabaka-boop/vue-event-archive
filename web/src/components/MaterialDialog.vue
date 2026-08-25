<script setup>
import { reactive, ref, watch } from 'vue'
import { api, MATERIAL_KIND_LABELS } from '../api.js'
import { toast } from '../toast.js'

const props = defineProps({ show: Boolean, eventId: Number, sessions: Array })
const emit = defineEmits(['close', 'saved'])

const kinds = Object.entries(MATERIAL_KIND_LABELS)
const form = reactive({ title: '', kind: 'doc', url: '', session_id: '', note: '' })
const saving = ref(false)

watch(
  () => props.show,
  (val) => {
    if (val) {
      form.title = ''
      form.kind = 'doc'
      form.url = ''
      form.session_id = ''
      form.note = ''
    }
  }
)

async function submit() {
  if (!form.title.trim()) {
    toast('请填写素材名称', 'error')
    return
  }
  saving.value = true
  try {
    await api.post(`/events/${props.eventId}/materials`, {
      title: form.title.trim(),
      kind: form.kind,
      url: form.url.trim(),
      session_id: form.session_id || null,
      note: form.note.trim()
    })
    toast('素材已登记')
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
          <span>登记活动素材</span>
          <button class="btn ghost sm" @click="emit('close')">✕</button>
        </div>
        <div class="modal-b">
          <div class="field">
            <label>素材名称 *</label>
            <input class="input" v-model="form.title" placeholder="例如：主视觉海报 / 议程文档" />
          </div>
          <div class="field" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div>
              <label>素材类型</label>
              <select class="select" v-model="form.kind">
                <option v-for="[k, lbl] in kinds" :key="k" :value="k">{{ lbl }}</option>
              </select>
            </div>
            <div>
              <label>关联场次</label>
              <select class="select" v-model="form.session_id">
                <option value="">活动整体素材</option>
                <option v-for="s in sessions" :key="s.id" :value="s.id">{{ s.name }}</option>
              </select>
            </div>
          </div>
          <div class="field">
            <label>素材链接 / 网盘地址</label>
            <input class="input" v-model="form.url" placeholder="https://…" />
          </div>
          <div class="field">
            <label>说明</label>
            <textarea class="textarea" v-model="form.note" placeholder="版本、用途、注意事项等"></textarea>
          </div>
        </div>
        <div class="modal-f">
          <button class="btn" @click="emit('close')">取消</button>
          <button class="btn primary" :disabled="saving" @click="submit">登记素材</button>
        </div>
      </div>
    </div>
  </transition>
</template>

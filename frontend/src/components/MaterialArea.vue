<template>
  <div class="card">
    <div class="card-title">
      <span>素材区域</span>
      <button class="btn-sm" @click="showModal = true">+ 登记素材</button>
    </div>

    <div v-if="materials.length === 0" class="empty">还没有登记素材</div>

    <div v-for="m in materials" :key="m.id" class="mat-item">
      <div class="flex" style="min-width:0">
        <span class="mat-icon">{{ iconFor(m.kind) }}</span>
        <div style="min-width:0">
          <div style="font-weight:500">
            <a v-if="m.url" :href="m.url" target="_blank">{{ m.title }}</a>
            <span v-else>{{ m.title }}</span>
          </div>
          <div class="text-muted text-sm" style="margin-top:2px">
            <span v-if="m.kind">{{ kindLabel(m.kind) }}</span>
            <span v-if="sessionName(m.session_id)" style="margin-left:8px">场次：{{ sessionName(m.session_id) }}</span>
            <span v-if="m.note" style="margin-left:8px">{{ m.note }}</span>
          </div>
        </div>
      </div>
      <button class="btn-ghost btn-sm" style="color:#dc2626" @click="remove(m)">删除</button>
    </div>

    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal">
        <div class="modal-title">登记素材</div>
        <div class="mb-12">
          <label>素材标题 *</label>
          <input v-model="form.title" placeholder="例如：主视觉海报 / 嘉宾PPT" />
        </div>
        <div class="row mb-12">
          <div>
            <label>类型</label>
            <select v-model="form.kind">
              <option value="file">文件</option>
              <option value="image">图片</option>
              <option value="video">视频</option>
              <option value="link">链接</option>
              <option value="doc">文档</option>
            </select>
          </div>
          <div>
            <label>关联场次</label>
            <select v-model="form.session_id">
              <option :value="null">不关联（活动级）</option>
              <option v-for="s in sessions" :key="s.id" :value="s.id">{{ s.name }}</option>
            </select>
          </div>
        </div>
        <div class="mb-12">
          <label>链接地址</label>
          <input v-model="form.url" placeholder="https://... 或网盘链接" />
        </div>
        <div class="mb-12">
          <label>备注</label>
          <textarea v-model="form.note" placeholder="版本、说明等"></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn-secondary" @click="showModal = false">取消</button>
          <button @click="submit" :disabled="!form.title.trim()">登记</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { api } from '../api'

const props = defineProps({
  eventId: { type: Number, required: true },
  materials: { type: Array, default: () => [] },
  sessions: { type: Array, default: () => [] },
})
const emit = defineEmits(['refresh'])

const showModal = ref(false)
const form = reactive({ title: '', url: '', kind: 'file', note: '', session_id: null })

function iconFor(kind) {
  const map = { image: '🖼️', video: '🎬', link: '🔗', doc: '📄', file: '📎' }
  return map[kind] || '📎'
}
function kindLabel(k) {
  const map = { file: '文件', image: '图片', video: '视频', link: '链接', doc: '文档' }
  return map[k] || k
}
function sessionName(sid) {
  const s = props.sessions.find((x) => x.id === sid)
  return s ? s.name : ''
}

async function submit() {
  try {
    await api.createMaterial({
      event_id: props.eventId,
      session_id: form.session_id,
      title: form.title,
      url: form.url,
      kind: form.kind,
      note: form.note,
    })
    showModal.value = false
    Object.assign(form, { title: '', url: '', kind: 'file', note: '', session_id: null })
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}

async function remove(m) {
  if (!confirm(`确定删除素材「${m.title}」吗？`)) return
  try {
    await api.deleteMaterial(m.id)
    emit('refresh')
  } catch (e) {
    alert(e.message)
  }
}
</script>

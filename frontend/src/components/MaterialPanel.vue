<script setup>
import { reactive, ref } from 'vue'
import { api } from '../api.js'

const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['updated', 'error'])

const showForm = ref(false)
const form = reactive({ title: '', kind: 'doc', link: '', note: '' })
const kinds = [
  { k: 'doc', label: '文档' }, { k: 'slide', label: '演示' },
  { k: 'image', label: '图片' }, { k: 'video', label: '视频' }, { k: 'other', label: '其他' }
]

async function submit() {
  if (!form.title.trim()) { emit('error', '请填写素材标题'); return }
  try {
    const ev = await api.createMaterial(props.event.id, { ...form })
    Object.assign(form, { title: '', kind: 'doc', link: '', note: '' })
    showForm.value = false
    emit('updated', ev, '素材已登记')
  } catch (e) { emit('error', e.message) }
}

async function remove(m) {
  if (!confirm(`删除素材「${m.title}」？`)) return
  try {
    const ev = await api.deleteMaterial(m.id)
    emit('updated', ev, '素材已删除')
  } catch (e) { emit('error', e.message) }
}
</script>

<template>
  <div class="card">
    <div class="inline">
      <h2 style="margin:0">素材区域</h2>
      <span class="spacer"></span>
      <button class="small primary" @click="showForm = !showForm">+ 登记素材</button>
    </div>

    <div v-if="showForm" class="card" style="margin-top:12px;background:#fafafa">
      <div class="row">
        <label class="field col"><span>标题 *</span><input v-model="form.title" /></label>
        <label class="field col" style="max-width:140px"><span>类型</span>
          <select v-model="form.kind">
            <option v-for="o in kinds" :key="o.k" :value="o.k">{{ o.label }}</option>
          </select>
        </label>
      </div>
      <label class="field"><span>链接 / 位置</span>
        <input v-model="form.link" placeholder="https:// 或 文件路径" /></label>
      <label class="field"><span>备注</span><input v-model="form.note" /></label>
      <div class="inline" style="justify-content:flex-end">
        <button @click="showForm = false">取消</button>
        <button class="primary" @click="submit">登记</button>
      </div>
    </div>

    <table v-if="event.materials.length" style="margin-top:12px">
      <thead><tr><th>标题</th><th>类型</th><th>链接</th><th></th></tr></thead>
      <tbody>
        <tr v-for="m in event.materials" :key="m.id">
          <td>{{ m.title }}<div class="tiny muted" v-if="m.note">{{ m.note }}</div></td>
          <td class="tiny">{{ (kinds.find(k => k.k === m.kind) || {}).label || m.kind }}</td>
          <td class="tiny">
            <a v-if="m.link" :href="m.link" target="_blank" rel="noopener">打开</a>
            <span v-else class="muted">—</span>
          </td>
          <td><button class="small danger" @click="remove(m)">删除</button></td>
        </tr>
      </tbody>
    </table>
    <div v-else class="empty tiny">还没有素材记录。</div>
  </div>
</template>

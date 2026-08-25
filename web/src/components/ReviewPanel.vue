<script setup>
import { ref, watch } from 'vue'
import { api } from '../api'
import { REVIEW_RESULT, label } from '../labels'

const props = defineProps({
  targetType: { type: String, required: true }, // event | session
  targetId: { type: Number, required: true },
  title: { type: String, default: '审阅意见' },
})
const emit = defineEmits(['reviewed'])

const list = ref([])
const error = ref('')
const form = ref({ reviewer: '', result: 'comment', content: '' })
const formError = ref('')
const saving = ref(false)

async function load() {
  try {
    list.value = await api.listReviews(props.targetType, props.targetId)
  } catch (e) {
    error.value = e.message
  }
}

async function submit() {
  formError.value = ''
  if (!form.value.content.trim()) {
    formError.value = '请填写审阅意见'
    return
  }
  saving.value = true
  try {
    await api.createReview({
      target_type: props.targetType,
      target_id: props.targetId,
      reviewer: form.value.reviewer,
      result: form.value.result,
      content: form.value.content,
    })
    form.value.content = ''
    await load()
    emit('reviewed')
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

watch(() => [props.targetType, props.targetId], load, { immediate: true })
</script>

<template>
  <div>
    <div class="card-title">{{ title }}</div>
    <label class="field"><span>审阅人</span><input v-model="form.reviewer" placeholder="你的名字" /></label>
    <label class="field">
      <span>结论</span>
      <select v-model="form.result">
        <option v-for="(v, k) in REVIEW_RESULT" :key="k" :value="k">{{ v }}</option>
      </select>
    </label>
    <label class="field"><span>意见内容 *</span><textarea v-model="form.content" placeholder="写下审阅意见，将留痕到历史记录"></textarea></label>
    <div v-if="formError" class="error-tip">{{ formError }}</div>
    <div style="text-align:right; margin-bottom:16px">
      <button class="primary small" :disabled="saving" @click="submit">提交意见</button>
    </div>
    <div v-if="error" class="error-tip">{{ error }}</div>
    <div v-if="list.length === 0" class="empty" style="padding:16px 0">暂无审阅记录</div>
    <ul v-else class="timeline">
      <li v-for="r in list" :key="r.id">
        <div class="t-summary">
          <span class="badge" :class="r.result">{{ label(REVIEW_RESULT, r.result) }}</span>
          {{ r.content }}
        </div>
        <div class="t-meta">{{ r.reviewer || '匿名' }} · {{ r.created_at }}</div>
      </li>
    </ul>
  </div>
</template>

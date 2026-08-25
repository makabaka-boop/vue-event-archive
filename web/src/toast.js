import { reactive } from 'vue'

export const toastState = reactive({ message: '', type: 'success', visible: false })
let timer = null

export function toast(message, type = 'success') {
  toastState.message = message
  toastState.type = type
  toastState.visible = true
  clearTimeout(timer)
  timer = setTimeout(() => { toastState.visible = false }, 2600)
}

/* Status metadata shared across views: labels, colors and allowed transitions. */

export const EVENT_STATUS = {
  draft: { label: '草稿', color: '#6b7280' },
  published: { label: '已发布', color: '#2563eb' },
  archived: { label: '已归档', color: '#9333ea' }
}

export const SESSION_STATUS = {
  planned: { label: '筹备中', color: '#6b7280' },
  open: { label: '开放报名', color: '#16a34a' },
  closed: { label: '已结束', color: '#b45309' }
}

export const REG_STATUS = {
  pending: { label: '待确认', color: '#b45309' },
  confirmed: { label: '已确认', color: '#16a34a' },
  cancelled: { label: '已取消', color: '#dc2626' }
}

export const REVIEW_DECISION = {
  comment: { label: '一般意见', color: '#6b7280' },
  approved: { label: '通过', color: '#16a34a' },
  changes_requested: { label: '需修改', color: '#dc2626' }
}

// Next-status options offered on the detail page (simple forward-ish flow).
export const EVENT_STATUS_FLOW = ['draft', 'published', 'archived']

export function label(map, key) {
  return (map[key] && map[key].label) || key
}

export function color(map, key) {
  return (map[key] && map[key].color) || '#6b7280'
}

export function fmt(ts) {
  if (!ts) return ''
  return String(ts).replace('T', ' ').slice(0, 16)
}

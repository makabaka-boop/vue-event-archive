const BASE = ''

async function request(url, options = {}) {
  const res = await fetch(BASE + url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || '请求失败')
  }
  return res.json()
}

export const api = {
  listEvents: (params = {}) => {
    const q = new URLSearchParams()
    if (params.status) q.set('status', params.status)
    if (params.keyword) q.set('keyword', params.keyword)
    const qs = q.toString()
    return request(`/api/events${qs ? '?' + qs : ''}`)
  },
  getEvent: (id) => request(`/api/events/${id}`),
  createEvent: (data) => request('/api/events', { method: 'POST', body: JSON.stringify(data) }),
  updateEvent: (id, data) => request(`/api/events/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  getSession: (id) => request(`/api/sessions/${id}`),
  createSession: (data) => request('/api/sessions', { method: 'POST', body: JSON.stringify(data) }),
  updateSession: (id, data) => request(`/api/sessions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteSession: (id) => request(`/api/sessions/${id}`, { method: 'DELETE' }),

  createRegistration: (data) => request('/api/registrations', { method: 'POST', body: JSON.stringify(data) }),
  updateRegistration: (id, data) => request(`/api/registrations/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteRegistration: (id) => request(`/api/registrations/${id}`, { method: 'DELETE' }),

  createMaterial: (data) => request('/api/materials', { method: 'POST', body: JSON.stringify(data) }),
  deleteMaterial: (id) => request(`/api/materials/${id}`, { method: 'DELETE' }),

  createReview: (data) => request('/api/reviews', { method: 'POST', body: JSON.stringify(data) }),

  getHistory: (id) => request(`/api/events/${id}/history`),
}

export const STATUS_LABELS = {
  draft: '草稿',
  published: '已发布',
  archived: '已归档',
  planning: '筹备中',
  open: '报名中',
  closed: '已结束',
  cancelled: '已取消',
  pending: '待确认',
  confirmed: '已确认',
  rejected: '已拒绝',
  checked_in: '已签到',
}

export const REVIEW_RESULT_LABELS = {
  comment: '意见',
  approve: '通过',
  reject: '驳回',
}

export function statusClass(status) {
  const map = {
    draft: 'status-draft',
    published: 'status-published',
    archived: 'status-archived',
    planning: 'status-planning',
    open: 'status-open',
    closed: 'status-closed',
    cancelled: 'status-cancelled',
    pending: 'status-pending',
    confirmed: 'status-confirmed',
    rejected: 'status-rejected',
    checked_in: 'status-checked-in',
  }
  return map[status] || ''
}

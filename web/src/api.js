const BASE = '/api'

async function req(method, url, body) {
  const res = await fetch(BASE + url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || `请求失败(${res.status})`)
  return data
}

export const api = {
  // 活动
  listEvents: (params = {}) => req('GET', '/events?' + new URLSearchParams(Object.entries(params).filter(([, v]) => v))),
  getEvent: (id) => req('GET', `/events/${id}`),
  createEvent: (data) => req('POST', '/events', data),
  updateEvent: (id, data) => req('PATCH', `/events/${id}`, data),
  setEventStatus: (id, status) => req('POST', `/events/${id}/status`, { status }),
  // 场次
  createSession: (eventId, data) => req('POST', `/events/${eventId}/sessions`, data),
  updateSession: (id, data) => req('PATCH', `/sessions/${id}`, data),
  setSessionStatus: (id, status) => req('POST', `/sessions/${id}/status`, { status }),
  // 报名
  listRegistrations: (sessionId, status) =>
    req('GET', `/sessions/${sessionId}/registrations${status ? '?status=' + status : ''}`),
  createRegistration: (sessionId, data) => req('POST', `/sessions/${sessionId}/registrations`, data),
  setRegistrationStatus: (id, status) => req('PATCH', `/registrations/${id}/status`, { status }),
  // 素材
  createMaterial: (eventId, data) => req('POST', `/events/${eventId}/materials`, data),
  // 审阅
  listReviews: (targetType, targetId) => req('GET', `/reviews?target_type=${targetType}&target_id=${targetId}`),
  createReview: (data) => req('POST', '/reviews', data),
  // 历史
  eventHistory: (eventId) => req('GET', `/events/${eventId}/history`),
}

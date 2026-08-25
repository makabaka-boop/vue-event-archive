// Thin fetch wrapper around the backend API. Vite proxies /api -> :8131.
const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined
  })
  if (!res.ok) {
    let detail = ''
    try { detail = (await res.json()).error } catch (e) { /* ignore */ }
    throw new Error(detail || `请求失败 (${res.status})`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  // events
  listEvents: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v != null)
    ).toString()
    return request(`/events${qs ? '?' + qs : ''}`)
  },
  getEvent: (id) => request(`/events/${id}`),
  createEvent: (body) => request('/events', { method: 'POST', body }),
  updateEvent: (id, body) => request(`/events/${id}`, { method: 'PUT', body }),
  setEventStatus: (id, status) =>
    request(`/events/${id}/status`, { method: 'POST', body: { status } }),

  // sessions
  createSession: (id, body) =>
    request(`/events/${id}/sessions`, { method: 'POST', body }),
  updateSession: (sid, body) =>
    request(`/sessions/${sid}`, { method: 'PUT', body }),
  deleteSession: (sid) => request(`/sessions/${sid}`, { method: 'DELETE' }),

  // registrations
  createRegistration: (id, body) =>
    request(`/events/${id}/registrations`, { method: 'POST', body }),
  setRegistrationStatus: (rid, status) =>
    request(`/registrations/${rid}/status`, { method: 'POST', body: { status } }),

  // materials
  createMaterial: (id, body) =>
    request(`/events/${id}/materials`, { method: 'POST', body }),
  deleteMaterial: (mid) => request(`/materials/${mid}`, { method: 'DELETE' }),

  // reviews
  createReview: (id, body) =>
    request(`/events/${id}/reviews`, { method: 'POST', body }),

  // versions / history
  listVersions: (id) => request(`/events/${id}/versions`),
  getVersion: (vid) => request(`/versions/${vid}`)
}

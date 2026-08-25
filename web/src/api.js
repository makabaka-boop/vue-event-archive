const ACTOR_KEY = 'ea_actor'

export function getActor() {
  return localStorage.getItem(ACTOR_KEY) || '协作员'
}

export function setActor(name) {
  localStorage.setItem(ACTOR_KEY, name || '协作员')
}

async function request(method, path, body) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify({ ...body, actor: getActor() }) : undefined
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `请求失败（${res.status}）`)
  }
  return data
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body)
}

export const STATUS_LABELS = {
  event: { draft: '草稿', published: '已发布', archived: '已归档' },
  session: { scheduled: '待进行', finished: '已结束', cancelled: '已取消' },
  registration: { pending: '待确认', confirmed: '已确认', rejected: '已谢绝', cancelled: '已取消' },
  review: { approved: '通过', changes: '需修改', rejected: '不通过' }
}

export const MATERIAL_KIND_LABELS = {
  doc: '文档', image: '图片', video: '视频', link: '链接', other: '其他'
}

export const EVENT_TRANSITIONS = {
  draft: [{ status: 'published', label: '发布活动' }],
  published: [
    { status: 'archived', label: '归档' },
    { status: 'draft', label: '撤回草稿' }
  ],
  archived: [{ status: 'published', label: '重新发布' }]
}

export const SESSION_TRANSITIONS = {
  scheduled: [
    { status: 'finished', label: '结束' },
    { status: 'cancelled', label: '取消' }
  ],
  cancelled: [{ status: 'scheduled', label: '恢复安排' }],
  finished: []
}

export const REGISTRATION_TRANSITIONS = {
  pending: [
    { status: 'confirmed', label: '确认' },
    { status: 'rejected', label: '谢绝' },
    { status: 'cancelled', label: '取消' }
  ],
  confirmed: [{ status: 'cancelled', label: '取消报名' }],
  rejected: [{ status: 'pending', label: '重新待确认' }],
  cancelled: [{ status: 'pending', label: '重新待确认' }]
}

export function statusClass(kind, status) {
  return `badge badge-${kind}-${status}`
}

export const EVENT_STATUS = { draft: '草稿', published: '已发布', archived: '已归档' }
export const SESSION_STATUS = { scheduled: '待开始', open: '报名中', finished: '已结束', cancelled: '已取消' }
export const REG_STATUS = { pending: '待确认', confirmed: '已确认', cancelled: '已取消' }
export const REVIEW_RESULT = { comment: '意见', approve: '通过', changes: '需修改', reject: '驳回' }
export const MATERIAL_KIND = { link: '链接', file: '文件', text: '文本' }

export function label(map, key) {
  return map[key] || key || '-'
}

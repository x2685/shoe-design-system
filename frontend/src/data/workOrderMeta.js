// 工单状态与优先级展示元数据
export const WORK_ORDER_STATUS = {
  pending: { label: '待生产', type: 'warning' },
  in_progress: { label: '生产中', type: 'primary' },
  completed: { label: '已完成', type: 'success' },
  cancelled: { label: '已取消', type: 'info' },
}

export const WORK_ORDER_PRIORITY = {
  normal: { label: '普通', type: 'info' },
  urgent: { label: '加急', type: 'warning' },
  critical: { label: '特急', type: 'danger' },
}

export const WORK_ORDER_STATUS_OPTIONS = Object.entries(WORK_ORDER_STATUS).map(
  ([value, meta]) => ({ value, label: meta.label }),
)

export const WORK_ORDER_PRIORITY_OPTIONS = Object.entries(WORK_ORDER_PRIORITY).map(
  ([value, meta]) => ({ value, label: meta.label }),
)

// 工单操作记录（审计事件）动作标签
export const WORK_ORDER_EVENT_ACTIONS = {
  created: { label: '创建工单' },
  updated: { label: '编辑工单' },
  status_changed: { label: '状态流转' },
}

// 未知状态 / 优先级 / 动作的安全回退，避免页面渲染空标签
export function getWorkOrderStatusMeta(value) {
  return WORK_ORDER_STATUS[value] || { label: value || '—', type: 'info' }
}

export function getWorkOrderPriorityMeta(value) {
  return WORK_ORDER_PRIORITY[value] || { label: value || '—', type: 'info' }
}

export function getWorkOrderEventActionMeta(action) {
  return WORK_ORDER_EVENT_ACTIONS[action] || { label: action || '未知操作' }
}

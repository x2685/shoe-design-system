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

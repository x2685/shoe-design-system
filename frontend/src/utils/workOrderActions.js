// 工单状态流转按钮的可用条件（纯逻辑，供工单页面与单元测试共用）
export function canStartWorkOrder(status) {
  return status === 'pending'
}

export function canCompleteWorkOrder(status) {
  return status === 'in_progress'
}

export function canCancelWorkOrder(status) {
  return ['pending', 'in_progress'].includes(status)
}

export function canRestoreWorkOrder(status) {
  return status === 'cancelled'
}

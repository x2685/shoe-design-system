import http from './http'

// 工单列表：GET /api/v1/work-orders
export function fetchWorkOrders(params) {
  return http.get('/work-orders', { params }).then((response) => response.data)
}

// 工单详情：GET /api/v1/work-orders/{id}
export function fetchWorkOrder(id) {
  return http.get(`/work-orders/${id}`).then((response) => response.data)
}

// 创建并下发工单：POST /api/v1/work-orders
export function createWorkOrder(payload) {
  return http.post('/work-orders', payload).then((response) => response.data)
}

// 编辑工单基础信息：PUT /api/v1/work-orders/{id}
export function updateWorkOrder(id, payload) {
  return http.put(`/work-orders/${id}`, payload).then((response) => response.data)
}

// 更新工单状态：PATCH /api/v1/work-orders/{id}/status
export function updateWorkOrderStatus(id, status) {
  return http.patch(`/work-orders/${id}/status`, { status }).then((response) => response.data)
}

// 工单操作记录：GET /api/v1/work-orders/{id}/events（按时间倒序）
// 失败提示由页面自行处理，避免阻断工单主流程或重复弹错
export function fetchWorkOrderEvents(id) {
  return http
    .get(`/work-orders/${id}/events`, { skipErrorMessage: true })
    .then((response) => response.data)
}

// 工单 PDF：GET /api/v1/work-orders/{id}/pdf
export function fetchWorkOrderPdf(id) {
  return http
    .get(`/work-orders/${id}/pdf`, { responseType: 'blob' })
    .then((response) => ({ blob: response.data, headers: response.headers }))
}

// 工艺 PDF：GET /api/v1/work-orders/{id}/process-pdf
export function fetchWorkOrderProcessPdf(id) {
  return http
    .get(`/work-orders/${id}/process-pdf`, { responseType: 'blob' })
    .then((response) => ({ blob: response.data, headers: response.headers }))
}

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

// 工单 PDF：GET /api/v1/work-orders/{id}/pdf
export function fetchWorkOrderPdf(id) {
  return http
    .get(`/work-orders/${id}/pdf`, { responseType: 'blob' })
    .then((response) => ({ blob: response.data, headers: response.headers }))
}

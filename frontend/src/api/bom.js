import http from './http'

// BOM 核算：POST /api/v1/bom/calculate
export function calculateBom(payload) {
  return http.post('/bom/calculate', payload).then((response) => response.data)
}

// 核算记录列表：GET /api/v1/bom
export function fetchBomRecords(params) {
  return http.get('/bom', { params }).then((response) => response.data)
}

// 核算记录详情：GET /api/v1/bom/{id}
export function fetchBomRecord(id) {
  return http.get(`/bom/${id}`).then((response) => response.data)
}

// 导出 BOM 物料清单 CSV（二进制流）：GET /api/v1/bom/{id}/csv
export function exportBomCsv(bomId) {
  return http
    .get(`/bom/${bomId}/csv`, { responseType: 'blob', skipErrorMessage: true })
    .then((response) => ({ blob: response.data, headers: response.headers }))
}

// 删除核算记录：DELETE /api/v1/bom/{id}
export function deleteBomRecord(bomId) {
  return http
    .delete(`/bom/${bomId}`, { skipErrorMessage: true })
    .then((response) => response.data)
}

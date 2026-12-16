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

import http from './http'

// 素材检索：GET /api/v1/materials
export function fetchMaterials(params) {
  return http.get('/materials', { params }).then((response) => response.data)
}

// 素材详情：GET /api/v1/materials/{id}
export function fetchMaterial(id) {
  return http.get(`/materials/${id}`).then((response) => response.data)
}

// 上传素材：POST /api/v1/materials/upload（multipart）
export function uploadMaterial({ file, name, description = '', category = '', autoTag = true }) {
  const form = new FormData()
  form.append('file', file)
  if (name) form.append('name', name)
  form.append('description', description)
  form.append('category', category)
  form.append('auto_tag', String(autoTag))
  return http.post('/materials/upload', form).then((response) => response.data)
}

// 手动修改标签：PUT /api/v1/materials/{id}/tags
export function updateMaterialTags(id, tags) {
  return http.put(`/materials/${id}/tags`, { tags }).then((response) => response.data)
}

// 标签汇总：GET /api/v1/materials/tags
export function fetchMaterialTags() {
  return http.get('/materials/tags').then((response) => response.data)
}

import http from './http'

// 项目列表：GET /api/v1/projects
export function fetchProjects(params) {
  return http.get('/projects', { params }).then((response) => response.data)
}

// 项目详情：GET /api/v1/projects/{id}
export function fetchProject(id) {
  return http.get(`/projects/${id}`).then((response) => response.data)
}

// 新建项目：POST /api/v1/projects
export function createProject(payload) {
  return http.post('/projects', payload).then((response) => response.data)
}

// 保存项目（含 meta 版本数据）：PUT /api/v1/projects/{id}
export function updateProject(id, payload) {
  return http.put(`/projects/${id}`, payload).then((response) => response.data)
}

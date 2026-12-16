import http from './http'

// 文生鞋面：POST /api/v1/generate/text
export function generateText({
  prompt,
  style = '',
  width = 1024,
  height = 1024,
  projectId,
  count = 1,
  outputMode = 'auto',
}) {
  return http
    .post('/generate/text', {
      prompt,
      style,
      width,
      height,
      project_id: projectId ?? null,
      count,
      output_mode: outputMode,
    })
    .then((response) => response.data)
}

// 图生鞋面 / 局部重绘：POST /api/v1/generate/image
export function generateImage({
  file,
  instruction,
  projectId,
  count = 1,
  outputMode = 'auto',
}) {
  const form = new FormData()
  form.append('file', file)
  form.append('instruction', instruction)
  form.append('count', count)
  form.append('output_mode', outputMode)
  if (projectId) form.append('project_id', projectId)
  return http.post('/generate/image', form).then((response) => response.data)
}

// 工艺解析：POST /api/v1/analyze
export function analyzeImage({ file, projectId }) {
  const form = new FormData()
  form.append('file', file)
  if (projectId) form.append('project_id', projectId)
  return http.post('/analyze', form).then((response) => response.data)
}

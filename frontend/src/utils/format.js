// 格式化后端返回的 ISO 时间，形如 2026-12-10 18:06
export function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const pad = (num) => String(num).padStart(2, '0')
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  return `${day} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

// 项目编号统一显示为 #0001
export function padId(id) {
  return `#${String(id ?? 0).padStart(4, '0')}`
}

// 文件大小格式化
export function formatFileSize(bytes) {
  const size = Number(bytes) || 0
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1024 / 1024).toFixed(2)} MB`
}

// 数值格式化：固定小数位，带千分位
export function formatDecimal(value, digits = 2) {
  const number = Number(value) || 0
  return number.toLocaleString('zh-CN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

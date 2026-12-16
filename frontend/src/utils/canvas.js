// 画布合成工具：把基础图 + 局部重绘图层合成为图片，并支持裁剪选区

export function loadImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image()
    // 同源（Vite 代理）或后端已开启 CORS 时可安全导出画布
    image.crossOrigin = 'anonymous'
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error('图片加载失败'))
    image.src = url
  })
}

/**
 * 合成当前设计画布。
 * baseUrl: 基础鞋面图
 * overlays: [{ x, y, w, h, image_url }] 归一化局部重绘图层
 * crop: 可选 { x, y, w, h } 归一化裁剪区域
 * maxSide: 输出最大边长，控制上传体积
 */
export async function composeCanvas({ baseUrl, overlays = [], crop = null, maxSide = 1600 }) {
  const base = await loadImage(baseUrl)
  const ratio = Math.min(1, maxSide / Math.max(base.naturalWidth, base.naturalHeight))
  const fullWidth = Math.max(1, Math.round(base.naturalWidth * ratio))
  const fullHeight = Math.max(1, Math.round(base.naturalHeight * ratio))

  const canvas = document.createElement('canvas')
  canvas.width = fullWidth
  canvas.height = fullHeight
  const context = canvas.getContext('2d')
  context.drawImage(base, 0, 0, fullWidth, fullHeight)

  for (const overlay of overlays) {
    if (!overlay?.image_url) continue
    const image = await loadImage(overlay.image_url)
    context.drawImage(
      image,
      overlay.x * fullWidth,
      overlay.y * fullHeight,
      overlay.w * fullWidth,
      overlay.h * fullHeight,
    )
  }

  if (!crop) return canvas

  const sx = Math.max(0, Math.floor(crop.x * fullWidth))
  const sy = Math.max(0, Math.floor(crop.y * fullHeight))
  const sw = Math.max(1, Math.round(crop.w * fullWidth))
  const sh = Math.max(1, Math.round(crop.h * fullHeight))

  const output = document.createElement('canvas')
  output.width = Math.min(sw, fullWidth - sx)
  output.height = Math.min(sh, fullHeight - sy)
  output
    .getContext('2d')
    .drawImage(canvas, sx, sy, output.width, output.height, 0, 0, output.width, output.height)
  return output
}

export function canvasToBlob(canvas, type = 'image/png', quality = 0.94) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error('画布导出失败'))),
      type,
      quality,
    )
  })
}

export function canvasToFile(canvas, filename = 'workbench.png') {
  return canvasToBlob(canvas).then(
    (blob) => new File([blob], filename, { type: 'image/png' }),
  )
}

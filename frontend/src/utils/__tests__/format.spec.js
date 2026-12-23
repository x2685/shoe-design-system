import { describe, expect, it } from 'vitest'
import { formatDateTime, formatDecimal, formatFileSize, padId } from '../format'

describe('format.padId', () => {
  it('不足四位补零并加 # 前缀', () => {
    expect(padId(1)).toBe('#0001')
    expect(padId(12)).toBe('#0012')
    expect(padId(123)).toBe('#0123')
  })

  it('超过四位原样展示', () => {
    expect(padId(12345)).toBe('#12345')
  })

  it('空值回退为 #0000', () => {
    expect(padId(0)).toBe('#0000')
    expect(padId(null)).toBe('#0000')
    expect(padId(undefined)).toBe('#0000')
  })
})

describe('format.formatDateTime', () => {
  it('格式化本地时间为 YYYY-MM-DD HH:mm', () => {
    expect(formatDateTime('2026-12-10T18:06:00')).toBe('2026-12-10 18:06')
    expect(formatDateTime('2026-01-02T03:04:05')).toBe('2026-01-02 03:04')
  })

  it('空值返回破折号', () => {
    expect(formatDateTime(null)).toBe('—')
    expect(formatDateTime('')).toBe('—')
    expect(formatDateTime(undefined)).toBe('—')
  })

  it('无法解析的值原样返回', () => {
    expect(formatDateTime('not-a-date')).toBe('not-a-date')
  })
})

describe('format.formatDecimal', () => {
  it('按固定小数位与千分位格式化', () => {
    expect(formatDecimal(1234.5)).toBe('1,234.50')
    expect(formatDecimal('1234.567')).toBe('1,234.57')
    expect(formatDecimal(0)).toBe('0.00')
  })

  it('支持自定义小数位', () => {
    expect(formatDecimal(1234.6, 0)).toBe('1,235')
    expect(formatDecimal(12.345, 3)).toBe('12.345')
  })

  it('空值或非数字回退为 0', () => {
    expect(formatDecimal(null)).toBe('0.00')
    expect(formatDecimal(undefined)).toBe('0.00')
    expect(formatDecimal('abc')).toBe('0.00')
  })
})

describe('format.formatFileSize', () => {
  it('按 B / KB / MB 格式化', () => {
    expect(formatFileSize(0)).toBe('0 B')
    expect(formatFileSize(512)).toBe('512 B')
    expect(formatFileSize(1024)).toBe('1.0 KB')
    expect(formatFileSize(1024 * 1024)).toBe('1.00 MB')
    expect(formatFileSize(null)).toBe('0 B')
  })
})

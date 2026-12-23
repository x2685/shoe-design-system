import { describe, expect, it } from 'vitest'
import {
  WORK_ORDER_EVENT_ACTIONS,
  WORK_ORDER_PRIORITY,
  WORK_ORDER_PRIORITY_OPTIONS,
  WORK_ORDER_STATUS,
  WORK_ORDER_STATUS_OPTIONS,
  getWorkOrderEventActionMeta,
  getWorkOrderPriorityMeta,
  getWorkOrderStatusMeta,
} from '../workOrderMeta'

describe('workOrderMeta 状态元数据', () => {
  it('四种工单状态的中文标签与 tag 类型正确', () => {
    expect(WORK_ORDER_STATUS).toEqual({
      pending: { label: '待生产', type: 'warning' },
      in_progress: { label: '生产中', type: 'primary' },
      completed: { label: '已完成', type: 'success' },
      cancelled: { label: '已取消', type: 'info' },
    })
  })

  it('状态选项数组保持固定顺序与字段结构', () => {
    expect(WORK_ORDER_STATUS_OPTIONS).toEqual([
      { value: 'pending', label: '待生产' },
      { value: 'in_progress', label: '生产中' },
      { value: 'completed', label: '已完成' },
      { value: 'cancelled', label: '已取消' },
    ])
  })

  it('已知状态返回对应元数据', () => {
    expect(getWorkOrderStatusMeta('in_progress')).toEqual({ label: '生产中', type: 'primary' })
    expect(getWorkOrderStatusMeta('cancelled')).toEqual({ label: '已取消', type: 'info' })
  })

  it('未知状态安全回退为原值 + info 类型', () => {
    expect(getWorkOrderStatusMeta('archived')).toEqual({ label: 'archived', type: 'info' })
    expect(getWorkOrderStatusMeta(undefined)).toEqual({ label: '—', type: 'info' })
    expect(getWorkOrderStatusMeta('')).toEqual({ label: '—', type: 'info' })
  })
})

describe('workOrderMeta 优先级元数据', () => {
  it('三种优先级的中文标签与 tag 类型正确', () => {
    expect(WORK_ORDER_PRIORITY).toEqual({
      normal: { label: '普通', type: 'info' },
      urgent: { label: '加急', type: 'warning' },
      critical: { label: '特急', type: 'danger' },
    })
  })

  it('优先级选项数组保持固定顺序与字段结构', () => {
    expect(WORK_ORDER_PRIORITY_OPTIONS).toEqual([
      { value: 'normal', label: '普通' },
      { value: 'urgent', label: '加急' },
      { value: 'critical', label: '特急' },
    ])
  })

  it('已知优先级返回对应元数据', () => {
    expect(getWorkOrderPriorityMeta('critical')).toEqual({ label: '特急', type: 'danger' })
  })

  it('未知优先级安全回退为原值 + info 类型', () => {
    expect(getWorkOrderPriorityMeta('low')).toEqual({ label: 'low', type: 'info' })
    expect(getWorkOrderPriorityMeta(undefined)).toEqual({ label: '—', type: 'info' })
  })
})

describe('workOrderMeta 审计事件动作标签', () => {
  it('三种事件动作映射为中文标签', () => {
    expect(WORK_ORDER_EVENT_ACTIONS).toEqual({
      created: { label: '创建工单' },
      updated: { label: '编辑工单' },
      status_changed: { label: '状态流转' },
    })
    expect(getWorkOrderEventActionMeta('created')).toEqual({ label: '创建工单' })
    expect(getWorkOrderEventActionMeta('updated')).toEqual({ label: '编辑工单' })
    expect(getWorkOrderEventActionMeta('status_changed')).toEqual({ label: '状态流转' })
  })

  it('未知动作回退为原值，空值回退为「未知操作」', () => {
    expect(getWorkOrderEventActionMeta('deleted')).toEqual({ label: 'deleted' })
    expect(getWorkOrderEventActionMeta(undefined)).toEqual({ label: '未知操作' })
    expect(getWorkOrderEventActionMeta('')).toEqual({ label: '未知操作' })
  })
})

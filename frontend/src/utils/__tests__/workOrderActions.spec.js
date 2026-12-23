import { describe, expect, it } from 'vitest'
import {
  canCancelWorkOrder,
  canCompleteWorkOrder,
  canRestoreWorkOrder,
  canStartWorkOrder,
} from '../workOrderActions'

describe('workOrderActions 工单状态按钮可用条件', () => {
  it.each([
    // status, 开始生产, 标记完成, 取消工单, 恢复待生产
    ['pending', true, false, true, false],
    ['in_progress', false, true, true, false],
    ['completed', false, false, false, false],
    ['cancelled', false, false, false, true],
  ])('%s 状态的可用操作', (status, start, complete, cancel, restore) => {
    expect(canStartWorkOrder(status)).toBe(start)
    expect(canCompleteWorkOrder(status)).toBe(complete)
    expect(canCancelWorkOrder(status)).toBe(cancel)
    expect(canRestoreWorkOrder(status)).toBe(restore)
  })

  it('未知或空状态不提供任何状态按钮', () => {
    for (const status of [undefined, null, '', 'archived']) {
      expect(canStartWorkOrder(status)).toBe(false)
      expect(canCompleteWorkOrder(status)).toBe(false)
      expect(canCancelWorkOrder(status)).toBe(false)
      expect(canRestoreWorkOrder(status)).toBe(false)
    }
  })
})

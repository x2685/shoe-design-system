import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '../auth'

function storeWithRole(role) {
  const store = useAuthStore()
  store.user = { username: 'tester', role, role_label: role }
  return store
}

describe('auth store 角色权限 getter', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })

  it.each([
    // role, canUseProjects, canUseBom, canUseWorkOrders
    ['designer', true, false, false],
    ['pattern_maker', false, true, true],
    ['admin', true, true, true],
  ])('%s 角色的模块权限', (role, projects, bom, workOrders) => {
    const store = storeWithRole(role)
    expect(store.canUseProjects).toBe(projects)
    expect(store.canUseBom).toBe(bom)
    expect(store.canUseWorkOrders).toBe(workOrders)
  })

  it('未登录或未知角色时全部无权限', () => {
    const store = useAuthStore()
    expect(store.isLoggedIn).toBe(false)
    expect(store.canUseProjects).toBe(false)
    expect(store.canUseBom).toBe(false)
    expect(store.canUseWorkOrders).toBe(false)

    store.user = { username: 'guest', role: 'unknown' }
    expect(store.canUseProjects).toBe(false)
    expect(store.canUseBom).toBe(false)
    expect(store.canUseWorkOrders).toBe(false)
  })

  it('setSession / logout 正确维护登录态与权限', () => {
    const store = useAuthStore()
    store.setSession({
      access_token: 'test-token',
      user: { username: 'maker', role: 'pattern_maker', role_label: '工厂版师' },
    })
    expect(store.isLoggedIn).toBe(true)
    expect(store.canUseProjects).toBe(false)
    expect(store.canUseBom).toBe(true)
    expect(store.canUseWorkOrders).toBe(true)

    store.logout()
    expect(store.isLoggedIn).toBe(false)
    expect(store.canUseBom).toBe(false)
    expect(store.canUseWorkOrders).toBe(false)
  })
})

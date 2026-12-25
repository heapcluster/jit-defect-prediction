import { expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import PredictView from '../src/views/PredictView.vue'
import { projectNotice } from '../src/api/predict'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))
vi.mock('../src/api/datasets', () => ({ listDatasets: async () => ({ items: [] }) }))
vi.mock('../src/api/storage', () => ({ listFiles: async () => ({ items: [] }) }))
vi.mock('../src/api/predict', () => ({ __v_isRef: false, projectNotice: vi.fn(), importFile: vi.fn(), precheck: vi.fn() }))
vi.mock('../src/composables/usePageState', async () => {
  const { reactive } = await import('vue')
  return { usePageState: (_, factory) => ({ state: reactive(factory()), ready: Promise.resolve() }) }
})

it('updates the notice without blocking prediction or showing stale replies', async () => {
  const wrapper = shallowMount(PredictView, {
    global: { directives: { loading: {} }, stubs: {
      SectionCard: { template: '<section><slot/></section>' },
      'el-button': true, 'el-select': true, 'el-option': true, 'el-slider': true,
      'el-input-number': true, 'el-radio-group': true, 'el-radio-button': true,
      'el-table': true, 'el-table-column': true, 'el-pagination': true, 'el-input': true
    } }
  })
  const vm = wrapper.vm
  let finish
  projectNotice.mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
    .mockResolvedValueOnce('来源不同').mockResolvedValueOnce(null)
  vm.onSource({ kind: 'dataset', id: 'a' })
  vm.onValidated({ line: 'expert' })
  vm.onSavedModel('model1')
  await flushPromises()
  vm.onSavedModel('model2')
  await flushPromises()
  expect(wrapper.text()).toContain('来源不同')
  expect(vm.canRun).toBe(true)
  vm.onSource({ kind: 'dataset', id: 'b' })
  await flushPromises()
  finish('旧提示')
  await flushPromises()
  expect(wrapper.find('.project-notice').exists()).toBe(false)
  expect(projectNotice).toHaveBeenCalledTimes(3)
  wrapper.unmount()
})

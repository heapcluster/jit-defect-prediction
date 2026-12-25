import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import EvaluateView from '../src/views/EvaluateView.vue'
import { FIGURE_LABEL } from '../src/utils/format'
import * as evaluateApi from '../src/api/evaluate'
import { saveBlob } from '../src/utils/download'

const types = ['roc', 'pr', 'confusion', 'bar', 'threshold', 'distribution', 'calibration']
const result = {
  threshold: 0.5, sample_count: 100, pos: 20, neg: 80, metrics: { accuracy: 0.8 },
  figures: types.map(type => ({ type, url: `/api/evaluate/results/job_test/figures/${type}` }))
}

vi.mock('../src/api/datasets', () => ({ listDatasets: vi.fn(async () => ({ items: [] })) }))
vi.mock('../src/api/jobs', () => ({ getJob: vi.fn(async () => ({ job_id: 'job_test', status: 'success' })) }))
vi.mock('../src/api/evaluate', () => ({
  __v_isRef: false, precheck: vi.fn(),
  getResult: vi.fn(), getHistory: vi.fn(), figureBlob: vi.fn(), historyFigureBlob: vi.fn(),
  historyFigureUrl: (id, type) => `/api/evaluate/history/${id}/figures/${type}`
}))
vi.mock('../src/utils/download', () => ({ saveBlob: vi.fn() }))
vi.mock('../src/composables/usePageState', async () => {
  const { reactive } = await import('vue')
  return {
    usePageState: (page, factory) => reactive({
      state: { ...factory(), result_ref: { job_id: 'job_test' } },
      ready: Promise.resolve(), syncError: ''
    })
  }
})
vi.mock('../src/composables/useJob', async () => {
  const { ref } = await import('vue')
  return { useJob: () => ({
    job: ref(null), elapsed: ref(0), progress: ref(0), isRunning: ref(false),
    isSuccess: ref(false), isFailed: ref(false), isCancelled: ref(false),
    track: vi.fn(), adopt: vi.fn(), cancel: vi.fn(), reset: vi.fn()
  }) }
})

let wrapper
async function mountView() {
  evaluateApi.getResult.mockResolvedValue(result)
  evaluateApi.getHistory.mockResolvedValue({ ...result, name: 'history', evaluation_id: 'eva_test' })
  evaluateApi.figureBlob.mockResolvedValue({ data: new Blob(['png']) })
  evaluateApi.historyFigureBlob.mockResolvedValue({ data: new Blob(['png']) })
  wrapper = shallowMount(EvaluateView, {
    global: { directives: { loading: {} }, stubs: {
      'el-input': true, 'el-checkbox': true, 'el-slider': true, 'el-input-number': true,
      'el-table': true, 'el-table-column': true, 'el-pagination': true, 'el-skeleton': true,
      SectionCard: { template: '<section><slot/><slot name="aside"/><slot name="footer"/></section>' },
      PageHeader: { template: '<header><slot name="actions"/></header>' },
      'el-button': { props: ['disabled'], template: '<button :disabled="disabled"><slot/></button>' },
      'el-drawer': { props: ['modelValue'], template: '<aside v-if="modelValue"><slot/></aside>' }
    } }
  })
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  vi.clearAllMocks()
})

describe('evaluation figures', () => {
  it('renders seven result images with Chinese titles and downloads a new PNG', async () => {
    await mountView()
    expect(wrapper.findAll('figure')).toHaveLength(7)
    for (const type of types) {
      expect(wrapper.find(`img[alt="${FIGURE_LABEL[type]}"]`).attributes('src')).toContain(`/figures/${type}`)
    }
    expect(wrapper.text()).toContain('预计生成 7 张图')
    expect(wrapper.text()).toContain('样本少时仅供参考')
    const card = wrapper.findAll('figure').find(item => item.text().includes('概率校准图'))
    await card.find('button').trigger('click')
    await flushPromises()
    expect(evaluateApi.figureBlob).toHaveBeenCalledWith('job_test', 'calibration')
    expect(saveBlob).toHaveBeenCalledWith(expect.anything(), 'calibration.png')
  })

  it('renders saved new figures in history and downloads its PNG', async () => {
    await mountView()
    wrapper.vm.openHistory({ evaluation_id: 'eva_test' })
    await flushPromises()
    const history = wrapper.find('aside')
    expect(history.findAll('figure')).toHaveLength(7)
    expect(history.find('img[alt="阈值变化曲线"]').attributes('src')).toContain('/history/eva_test/figures/threshold')
    await history.findAll('figure').find(item => item.text().includes('阈值变化曲线')).find('button').trigger('click')
    await flushPromises()
    expect(evaluateApi.historyFigureBlob).toHaveBeenCalledWith('eva_test', 'threshold')
  })

  it('retries an image load error without affecting other charts', async () => {
    await mountView()
    const img = wrapper.find('img[alt="预测概率分布图"]')
    await img.trigger('error')
    expect(wrapper.findAll('img')).toHaveLength(6)
    const failed = wrapper.find('.figure-failed')
    await failed.find('button').trigger('click')
    expect(wrapper.findAll('img')).toHaveLength(7)
    expect(wrapper.find('img[alt="预测概率分布图"]').attributes('src')).toContain('?v=1')
  })
})

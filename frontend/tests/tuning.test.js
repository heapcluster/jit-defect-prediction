// [AI生成] 自动调参的参数输入、计数和结果图表
import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { ElButton, ElCheckbox, ElSwitch, ElInput, ElInputNumber } from 'element-plus'
import { trainingStage } from '../src/utils/paramLabels'
import { plan, recommended } from '../src/utils/tuning'
import AlgorithmEditor from '../src/components/AlgorithmEditor.vue'
import TuningChart from '../src/components/TuningChart.vue'
import EChart from '../src/components/EChart.vue'
import { saveBlob } from '../src/utils/download'

vi.mock('../src/utils/download', () => ({ saveBlob: vi.fn() }))
vi.mock('../src/components/EChart.vue', () => ({ default: { props: ['option'], template: '<div />' } }))

describe('grid plans', () => {
  it('counts products and decimal steps, keeping fixed values', () => {
    const p = plan({ algo: 'gbdt', params: { learning_rate: 0.1, n_estimators: 100, max_depth: 3 },
      rules: { learning_rate: { mode: 'range', start: '0.1', end: '0.3', step: '0.1' },
        n_estimators: { mode: 'list', text: '10,20' } } })
    expect(p.count).toBe(6)
    expect(p.payload.grid.learning_rate).toEqual([0.1, 0.2, 0.3])
    expect(p.payload.params).toEqual({ max_depth: 3 })
    expect(plan({ algo: 'rf', params: { n_estimators: 10, max_depth: 5 }, rules: recommended('rf') }).count).toBe(12)
  })

  it('rejects invalid ranges, repeats and excessive combinations', () => {
    for (const rule of [{ mode: 'range', start: 1, end: 10, step: 0 }, { mode: 'list', text: '1,1' },
      { mode: 'range', start: 1, end: 300, step: 1 }]) {
      expect(plan({ algo: 'lr', params: { C: 1 }, rules: { C: rule } }).error).toBeTruthy()
    }
  })

  it('updates candidates and switches back without losing the fixed value', async () => {
    const wrapper = mount(AlgorithmEditor, {
      global: { components: { ElButton, ElCheckbox, ElSwitch, ElInput, ElInputNumber } },
      props: { algorithms: [{ algo: 'lr', defaults: { C: 2, max_iter: 1000 } }], modelValue: [{ algo: 'lr', params: { C: 2 } }] }
    })
    const latest = () => wrapper.emitted('update:modelValue').at(-1)[0][0]
    await wrapper.find('.el-switch').trigger('click')
    expect(wrapper.findAll('select')).toHaveLength(2)
    expect(wrapper.get('select').findAll('option').map(o => o.text())).toEqual(['候选值', '范围'])
    expect(wrapper.text()).toContain('用逗号')
    expect(plan(latest()).payload.params.max_iter).toBe(1000)
    expect(plan(latest()).count).toBe(5)
    await wrapper.get('.variable input').setValue('0.1, 1, 10')
    expect(plan(latest()).count).toBe(3)
    await wrapper.get('select').setValue('range')
    expect(wrapper.text()).toContain('按步长递增')
    const fields = wrapper.findAll('.variable input')
    await fields[1].setValue('8')
    await fields[2].setValue('2')
    expect(plan(latest()).payload.grid.C).toEqual([2,4,6,8])
    await wrapper.find('.el-switch').trigger('click')
    expect(plan(latest()).payload.params).toEqual({ C: 2, max_iter: 1000 })
    wrapper.unmount()
  })
})

it.each([[1, 'line'], [2, 'heatmap'], [3, null]])('shows %i dimensional results', (n, type) => {
  const values = Object.fromEntries(['a','b','c'].slice(0,n).map(k => [k, 1]))
  const report = { algo: 'dt', metric: 'f1', best: 2, trials: [
    { index: 1, values, error: 'failed' },
    { index: 2, values: { ...values, a: 2 }, metrics: { train: { f1: 1 }, valid: { f1: 0.72 } } }
  ] }
  const wrapper = mount(TuningChart, { props: { report },
    global: { components: { ElButton }, stubs: { ElTable: true, ElTableColumn: true } } })
  expect(wrapper.text()).toContain('最佳 0.7200')
  if (type) expect(wrapper.getComponent(EChart).props('option').series[0].type).toBe(type)
  else expect(wrapper.findComponent(EChart).exists()).toBe(false)
  wrapper.get('button').element.click()
  expect(saveBlob.mock.lastCall[0].data).toContain('failed')
  wrapper.unmount()
})

it('localizes grid labels and reports a tie only for identical original scores', async () => {
  expect(trainingStage('ada 1/6 learning_rate=0.1 n_estimators=200')).toBe('ada 1/6 学习率=0.1 基学习器数量=200')
  const report = { algo: 'lr', metric: 'f1', best: 1,
    trials: [1, 101].map((C, i) => ({ index: i + 1, values: { C, max_iter: 1000 },
      metrics: { train: { f1: 0.8 }, valid: { f1: 0.707045735, auc: 0.795943 - i / 10000 } } })) }
  const wrapper = mount(TuningChart, { props: { report },
    global: { components: { ElButton }, stubs: { ElTable: true, ElTableColumn: true } } })
  expect(wrapper.text()).toContain('原始得分相同')
  expect(wrapper.text()).toContain('最大迭代次数')
  const option = wrapper.getComponent(EChart).props('option')
  expect(option.yAxis.name).toBe('最大迭代次数')
  expect(option.tooltip.formatter({ value: [0,0,0.707] })).toContain('最大迭代次数=1000')
  const changed = structuredClone(report)
  changed.trials[1].metrics.valid.f1 -= 0.000001
  await wrapper.setProps({ report: changed })
  expect(wrapper.text()).not.toContain('原始得分相同')
  wrapper.unmount()
})

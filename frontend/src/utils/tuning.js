import { paramLabel } from './paramLabels'

const trees = { n_estimators: '100, 200, 300', max_depth: '5, 10, 15, 20' }
const boost = { learning_rate: '0.05, 0.1', n_estimators: '100, 200' }
const presets = {
  lr: { C: '0.01, 0.1, 1, 10, 100' },
  dt: { max_depth: '5, 10, 15', min_samples_split: '2, 5' },
  rf: trees, et: trees, ada: boost, gbdt: boost, xgb: boost, lgbm: boost,
  svm: { C: '0.1, 1, 10' }, knn: { n_neighbors: '3, 5, 7, 11' },
  mlp: { alpha: '0.0001, 0.001, 0.01' },
  dnn: { dropout: '0.1, 0.2, 0.3' }, tabnet: { n_d: '8, 16, 32' }
}

export function recommended(algo) {
  return Object.fromEntries(Object.entries(presets[algo]).map(([key, text]) => [key, { mode: 'list', text }]))
}

const integers = new Set(['max_iter', 'max_depth', 'min_samples_split', 'n_estimators', 'num_leaves',
  'n_neighbors', 'epochs', 'batch_size', 'n_d', 'n_a'])
const choices = { kernel: ['linear', 'rbf', 'poly'], weights: ['uniform', 'distance'] }

function parse(key, value) {
  if (value == null || String(value).trim() === '') throw Error(paramLabel(key) + ' 不能为空')
  if (key === 'hidden_layers') {
    const layers = Array.isArray(value) ? value : String(value).split(/[,，]/).map(Number)
    if (!layers.length || layers.some(v => !Number.isInteger(v) || v <= 0)) throw Error('隐藏层大小应为正整数')
    return layers
  }
  if (choices[key]) {
    if (!choices[key].includes(value)) throw Error(paramLabel(key) + ' 可选 ' + choices[key].join('、'))
    return value
  }
  if (key === 'gamma' && ['scale', 'auto'].includes(value)) return value
  const n = Number(value)
  if (!Number.isFinite(n) || (integers.has(key) && !Number.isSafeInteger(n))) throw Error(paramLabel(key) + ' 数值或步长无效')
  if (['dropout', 'alpha'].includes(key) ? n < 0 : n <= 0) throw Error(paramLabel(key) + ' 超出可用范围')
  if (key === 'dropout' && n >= 1) throw Error('随机失活率应小于 1')
  if (['min_samples_split', 'num_leaves'].includes(key) && n < 2) throw Error(paramLabel(key) + ' 至少为 2')
  return n
}

function expand(key, rule) {
  let values
  if (rule.mode === 'range') {
    const start = parse(key, rule.start)
    const end = parse(key, rule.end)
    const step = Number(rule.step)
    if (!(end > start && step > 0 && Number.isFinite(step))) throw Error(paramLabel(key) + ' 终点应大于起点，步长应为正数')
    const count = Math.floor((end - start) / step + 1e-10) + 1
    if (count > 256) throw Error('请缩小范围，单次任务最多训练 256 次')
    values = Array.from({ length: count }, (_, i) => parse(key, Number((start + step * i).toPrecision(13))))
  } else {
    values = rule.text.split(key === 'hidden_layers' ? /[;；]/ : /[,，]/).map(x => parse(key, x.trim()))
  }
  if ((rule.mode === 'range' && values.length < 2) || new Set(values.map(v => JSON.stringify(v))).size !== values.length) {
    throw Error(paramLabel(key) + ' 至少需要两个不同的值，请勿重复')
  }
  return values
}

export function plan(item) {
  const grid = {}
  const params = {}
  let count = 1
  try {
    for (const [key, value] of Object.entries(item.params)) {
      const rule = item.rules?.[key]
      if (rule) {
        const values = expand(key, rule)
        if (values.length === 1) params[key] = values[0]
        else {
          grid[key] = values
          count *= values.length
        }
      } else params[key] = parse(key, value)
    }
    if (item.rules && count < 2) throw Error('至少一个参数需要两个不同的候选值或有效范围')
    if (count > 256) throw Error('请缩小范围，单次任务最多训练 256 次')
    return { count, payload: { algo: item.algo, params, grid } }
  } catch (error) {
    return { count: 0, error: error.message }
  }
}

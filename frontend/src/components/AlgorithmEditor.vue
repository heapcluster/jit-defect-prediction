<template>
  <div class="algo-editor">
    <div class="row-between toolbar">
      <span class="muted">已选 <strong>{{ selected.length }}</strong> / {{ algorithms.length }}</span>
      <div class="row">
        <el-button size="small" :disabled="disabled" @click="selectAll">全选</el-button>
        <el-button size="small" :disabled="disabled" @click="clearAll">清空</el-button>
      </div>
    </div>

    <div class="algo-grid">
      <div
        v-for="item in algorithms"
        :key="item.algo"
        class="algo-card"
        :class="{ on: isSelected(item.algo), disabled }"
      >
        <div class="algo-head">
          <el-checkbox
            :model-value="isSelected(item.algo)"
            :disabled="disabled"
            @change="(value) => toggle(item, value)"
          >
            <span class="algo-name">{{ item.description || item.algo }}</span>
            <span class="algo-code">{{ item.algo }}</span>
          </el-checkbox>
          <span class="pill">{{ familyLabel(item.family) }}</span>
        </div>
        <p class="algo-hint">{{ algoHint(item.algo) }}</p>
        <div v-if="isSelected(item.algo)" class="params">
          <div class="row-between">
            <el-switch
              :model-value="!!entry(item.algo).rules"
              active-text="自动调参"
              :disabled="disabled"
              @change="value => setRules(item.algo, value ? recommended(item.algo) : null)"
            />
          </div>
          <div v-if="entry(item.algo).rules" class="row-between">
            <el-button link type="primary" :disabled="disabled" @click="setRules(item.algo, recommended(item.algo))">
              使用推荐组合
            </el-button>
            <el-button link :disabled="disabled" @click="restoreDefaults(item)">恢复默认</el-button>
          </div>
          <div v-for="(value, key) in paramsOf(item.algo)" :key="key" class="param">
            <span>{{ paramLabel(key) }}</span>
            <select
              v-if="entry(item.algo).rules"
              :value="entry(item.algo).rules[key].mode"
              :aria-label="paramLabel(key) + '设置方式'"
              :disabled="disabled"
              @change="changeMode(item.algo, key, $event.target.value)"
            >
              <option value="list">候选值</option>
              <option v-if="typeof defaultsOf(item.algo)[key] === 'number'" value="range">范围</option>
            </select>
            <div v-if="entry(item.algo).rules?.[key]" class="variable">
              <template v-if="entry(item.algo).rules[key].mode === 'range'">
                <label v-for="(title, field) in rangeLabels" :key="field">
                  {{ title }}
                  <el-input v-model="entry(item.algo).rules[key][field]" size="small" :disabled="disabled" @input="emitSelected" />
                </label>
                <small>从起点按步长递增，不超过终点。</small>
              </template>
              <template v-else>
                <el-input v-model="entry(item.algo).rules[key].text" size="small" :disabled="disabled" @input="emitSelected" />
                <small>{{ candidateHint(key) }}</small>
              </template>
            </div>
            <el-input-number
              v-else-if="typeof defaultsOf(item.algo)[key] === 'number'"
              :model-value="Number(value)"
              :disabled="disabled"
              :controls="false"
              size="small"
              @update:model-value="(next) => setParam(item.algo, key, next)"
            />
            <el-input
              v-else
              :model-value="displayValue(value)"
              :disabled="disabled"
              size="small"
              @update:model-value="(next) => setParam(item.algo, key, parseValue(defaultsOf(item.algo)[key], next))"
            />
          </div>
          <div v-if="plan(entry(item.algo)).error" class="form-error">{{ plan(entry(item.algo)).error }}</div>
          <strong v-else class="estimate">预计训练 {{ plan(entry(item.algo)).count }} 次</strong>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { plan, recommended } from '../utils/tuning'

const props = defineProps({
  algorithms: { type: Array, default: () => [] },
  modelValue: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false }
})

const emit = defineEmits(['update:modelValue'])
const selected = ref([])

const FAMILY = {
  linear: '线性',
  tree: '树模型',
  ensemble: '集成',
  boosting: '提升树',
  svm: '支持向量机',
  neighbor: '近邻',
  neural: '神经网络'
}

const ALGO_HINT = {
  lr: '给每个特征加权求和，超过阈值判缺陷，快、好解释，学不会复杂关系',
  dt: '一层层问“这个特征大不大”得出结论，最好懂，但容易把噪声当规律',
  rf: '几百棵树各看一部分数据，最后投票，稳，不容易学过头',
  et: '和随机森林一样投票，但分叉点也随机，更快、更不容易学过头',
  ada: '逐棵种树，每棵重点纠正上一棵的错误，弱模型也能凑成强模型',
  gbdt: '逐棵种树，每棵只补上一棵没学好的部分，表格数据上通常很准',
  xgb: '梯度提升树的加强版，加了正则化和并行，业界最常用',
  lgbm: '另一个提升树实现，数据量大时更快更省内存',
  svm: '在两类样本间找“最宽的缝”把它们分开，样本少时好，多了慢',
  knn: '不训练，预测时跟着最像的几个邻居投票，简单，但数据多时慢',
  mlp: '两三层神经元的小型神经网络，能学复杂关系，需要更多数据',
  dnn: '更深更宽的神经网络，带 Dropout，数据多潜力高，数据少易学过头',
  tabnet: '专为表格数据设计的神经网络，会自己挑特征，准，但训练慢'
}

function algoHint(algo) {
  return ALGO_HINT[algo] || '暂无说明'
}

const PARAM_LABEL = {
  C: 'C',
  max_iter: '最大迭代',
  max_depth: '最大深度',
  min_samples_split: '最小分裂样本',
  n_estimators: '树数量',
  learning_rate: '学习率',
  num_leaves: '叶子数',
  kernel: '核函数',
  gamma: 'gamma',
  n_neighbors: '近邻数',
  weights: '权重',
  hidden_layers: '隐藏层',
  alpha: 'alpha',
  dropout: 'Dropout',
  epochs: '训练轮数',
  batch_size: '批大小',
  n_d: 'n_d',
  n_a: 'n_a'
}

function familyLabel(value) {
  return FAMILY[value] || value || '—'
}

function paramLabel(key) {
  return PARAM_LABEL[key] || key
}

function defaultsOf(algo) {
  return props.algorithms.find((item) => item.algo === algo)?.defaults || {}
}

function paramsOf(algo) {
  return selected.value.find((item) => item.algo === algo)?.params || {}
}

function isSelected(algo) {
  return selected.value.some((item) => item.algo === algo)
}

function clone(value) {
  return JSON.parse(JSON.stringify(value))
}

function candidateHint(key) {
  if (key === 'hidden_layers') return '每组代表一种网络结构，用分号分组，如 64,32;128,64。'
  if (key === 'kernel') return '用逗号分隔，可选 linear、rbf、poly。'
  if (key === 'weights') return '用逗号分隔，可选 uniform、distance。'
  if (key === 'gamma') return '用逗号分隔，可选 scale、auto 或正数。'
  return '用逗号分隔要试的值。只填一个值时，该项不变。'
}

function completeRules(params, rules) {
  return Object.fromEntries(Object.entries(params).map(([key, value]) =>
    [key, rules[key] || { mode: 'list', text: displayValue(value) }]))
}

function sync(value) {
  const normalized = (value || []).map((item) => ({
    ...clone(item),
    params: { ...clone(defaultsOf(item.algo)), ...(item.params || {}) }
  }))
  for (const item of normalized) {
    if (item.rules) item.rules = completeRules(item.params, item.rules)
  }
  if (JSON.stringify(normalized) !== JSON.stringify(selected.value)) {
    selected.value = normalized
  }
}

watch(() => props.modelValue, sync, { deep: true, immediate: true })

function emitSelected() {
  emit('update:modelValue', clone(selected.value))
}

const rangeLabels = { start: '起点', end: '终点', step: '步长' }
const entry = algo => selected.value.find(x => x.algo === algo)

function setRules(algo, rules) {
  if (rules) entry(algo).rules = completeRules(entry(algo).params, rules)
  else delete entry(algo).rules
  emitSelected()
}

function restoreDefaults(item) {
  entry(item.algo).params = clone(item.defaults)
  setRules(item.algo, null)
}

function changeMode(algo, key, mode) {
  const { rules, params } = entry(algo)
  const value = params[key]
  const current = rules[key]
  rules[key] = { text: displayValue(value), start: value, end: '', step: '', ...current, mode }
  emitSelected()
}

function toggle(item, checked) {
  if (checked) {
    if (!isSelected(item.algo)) {
      selected.value.push({ algo: item.algo, params: clone(item.defaults || {}) })
    }
  } else {
    selected.value = selected.value.filter((entry) => entry.algo !== item.algo)
  }
  emitSelected()
}

function selectAll() {
  selected.value = props.algorithms.map(item => entry(item.algo) || { algo: item.algo, params: clone(item.defaults || {}) })
  emitSelected()
}

function clearAll() {
  selected.value = []
  emitSelected()
}

function setParam(algo, key, value) {
  const entry = selected.value.find((item) => item.algo === algo)
  if (!entry) return
  entry.params[key] = value
  emitSelected()
}

function displayValue(value) {
  return Array.isArray(value) ? value.join(', ') : String(value ?? '')
}

function parseValue(original, text) {
  if (Array.isArray(original)) {
    return String(text)
      .split(',')
      .map((part) => Number(part.trim()))
      .filter((number) => Number.isFinite(number))
  }
  return text
}
</script>

<style scoped>
.param select {
  background: var(--surface-2);
  color: var(--text);
  border: 1px solid var(--rule);
  border-radius: 4px;
  padding: 4px;
}
.param:has(select) > :nth-child(3), .variable {
  grid-column: 1 / -1;
  width: 100%;
}
.variable { display: flex; flex-wrap: wrap; gap: 5px; }
.variable small { flex-basis: 100%; color: var(--text-soft); font-size: 12px; line-height: 1.5; }
.variable label { flex: 1; min-width: 48px; }
.estimate { font-size: 12px; color: var(--accent); }
.param :deep(.el-input-number) { width: 100%; min-width: 0; }
.algo-editor {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar {
  padding-bottom: 2px;
}

.algo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 10px;
}

.algo-card {
  border: 1px solid var(--rule);
  border-radius: 6px;
  background: var(--surface-2);
  padding: 12px;
  transition: border-color 0.12s ease, background 0.12s ease;
}

.algo-card.on {
  background: var(--surface-3);
  border-color: var(--accent-line);
}

.algo-card.disabled {
  opacity: 0.6;
}

.algo-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.algo-name {
  font-weight: 600;
  font-size: 13px;
  color: var(--text);
}

.algo-code {
  margin-left: 6px;
  font-family: var(--mono);
  font-size: 12px;
  color: var(--text-soft);
}

.algo-hint {
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-soft);
}

.params {
  margin-top: 10px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
}

.param {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr);
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-muted);
}

@media (max-width: 768px) {
  .algo-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

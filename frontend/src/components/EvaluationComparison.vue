<template>
  <div class="stack comparison">
    <div v-for="error in result.errors" :key="error.name" class="pill warning">{{ error.name }} · {{ error.message }}</div>
    <strong>{{ comparable ? '多模型对比' : '各模型评估结果' }}</strong>
    <p v-if="result.warning" class="pill warning">{{ result.warning }}，仅展示独立结果，不标记最优值。</p>
    <p v-else-if="comparable" class="muted">提交和真实标签一致。每列最高值以粗体标出，包含并列。</p>
    <el-table :data="result.models" size="small">
      <el-table-column prop="model_label" label="模型" fixed min-width="160" show-overflow-tooltip />
      <el-table-column prop="algorithm" label="算法" min-width="90" show-overflow-tooltip />
      <el-table-column prop="source_label" label="来源" min-width="110" show-overflow-tooltip />
      <el-table-column prop="sample_count" label="样本" sortable width="85" />
      <el-table-column v-for="key in keys" :key="key" :label="labels[key]" :prop="'metrics.' + key" sortable min-width="98" align="right">
        <template #default="{ row }">
          <span :class="{ best: comparable && row.metrics[key] === maxima[key] }">{{ formatPercent(row.metrics[key]) }}</span>
        </template>
      </el-table-column>
    </el-table>
    <template v-if="comparable">
      <div class="row wrap">
        <el-radio-group v-model="chart" size="small">
          <el-radio-button v-for="tab in tabs" :key="tab.key" :value="tab.key">{{ tab.name }}</el-radio-button>
        </el-radio-group>
        <el-select v-if="chart === 'threshold'" v-model="metric" size="small" style="width: 110px">
          <el-option v-for="key in ['precision', 'recall', 'f1']" :key="key" :value="key" :label="labels[key]" />
        </el-select>
      </div>
      <EChart :option="option" height="355px" />
      <p v-if="chart === 'radar'" class="muted">雷达图仅显示取值为 0–1 的指标，不含 MCC。</p>
      <p v-else-if="chart === 'threshold'" class="muted">虚线为本次统一分类阈值。</p>
    </template>
    <div class="row wrap">
      <strong>单模型详情</strong>
      <el-select :model-value="modelValue" style="width: 290px" @update:model-value="$emit('update:modelValue', $event)">
        <el-option v-for="(item, index) in result.models" :key="item.prefix" :label="item.model_label" :value="index" />
      </el-select>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import EChart from './EChart.vue'
import { formatPercent } from '../utils/format'

const props = defineProps({ result: { type: Object, required: true }, modelValue: { type: Number, default: 0 } })
defineEmits(['update:modelValue'])
const labels = { accuracy: '准确率', precision: '精确率', recall: '召回率', f1: 'F1', auc: 'AUC', ap: 'AP', mcc: 'MCC' }
const keys = computed(() => props.result.metric_names)
const comparable = computed(() => !props.result.warning && props.result.models.length > 1)
const maxima = computed(() => Object.fromEntries(keys.value.map(key =>
  [key, Math.max(...props.result.models.map(item => item.metrics[key] ?? -Infinity))]
)))
const chart = ref('bar')
const metric = ref('f1')
watch(() => props.result, () => { chart.value = 'bar' })
const radarKeys = computed(() => keys.value.filter(key => key !== 'mcc'))
const tabs = computed(() => [
  { key: 'bar', name: '指标柱状图' },
  ...(radarKeys.value.length >= 3 ? [{ key: 'radar', name: '雷达图' }] : []),
  ...(keys.value.includes('auc') ? [{ key: 'roc', name: 'ROC 曲线' }] : []),
  ...(keys.value.includes('ap') ? [{ key: 'pr', name: 'PR 曲线' }] : []),
  { key: 'threshold', name: '阈值变化' }
])
const option = computed(() => {
  const models = props.result.models
  const type = chart.value
  const textStyle = { color: '#a4b5cd' }
  const base = {
    textStyle, legend: { type: 'scroll', textStyle, right: 50, left: 16 },
    tooltip: { trigger: type === 'bar' ? 'axis' : 'item', renderMode: 'richText' },
    toolbox: { feature: { saveAsImage: { title: '下载 PNG', backgroundColor: '#172033', pixelRatio: 2 } } }
  }
  if (type === 'radar') {
    return { ...base, radar: { radius: '65%', center: ['50%', '55%'],
      indicator: radarKeys.value.map(key => ({ name: labels[key], max: 1 })) },
      series: [{ type: 'radar', data: models.map(item => ({
        name: item.model_label, value: radarKeys.value.map(key => item.metrics[key])
      })) }] }
  }
  const axis = { type: 'value', min: 0, max: 1, nameLocation: 'middle', nameGap: 30,
    splitLine: { lineStyle: { color: '#374459' } } }
  const grid = { top: 48, bottom: 54, left: 64, right: 28 }
  if (type === 'bar') {
    return { ...base, grid, xAxis: { type: 'category', data: keys.value.map(key => labels[key]) },
      yAxis: { ...axis, min: models.some(item => item.metrics.mcc < 0) ? -1 : 0 },
      series: models.map(item => ({ type: 'bar', name: item.model_label, barMaxWidth: 44,
        data: keys.value.map(key => item.metrics[key]) })) }
  }
  const [x, y] = { roc: ['假阳性率', '真阳性率'], pr: ['召回率', '精确率'], threshold: ['分类阈值', labels[metric.value]] }[type]
  const threshold = type === 'threshold'
  return { ...base, grid, xAxis: { ...axis, name: x }, yAxis: { ...axis, name: y },
    series: models.map((item, index) => ({
      type: 'line', name: item.model_label, showSymbol: false,
      data: item.curves[threshold ? metric.value : type],
      markLine: threshold && index === 0 ? { symbol: 'none', data: [{ xAxis: props.result.threshold }] } : undefined
    })) }
})
</script>

<style scoped>
.comparison { min-width: 0; margin-bottom: 18px; }
.best { color: #36bd9d; font-weight: 700; }
</style>

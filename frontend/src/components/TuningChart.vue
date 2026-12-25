<template>
  <section class="tuning">
    <div class="row-between">
      <strong>{{ report.algo.toUpperCase() }} · 验证集 {{ label }} 寻优</strong>
      <el-button size="small" @click="download">导出寻优记录</el-button>
    </div>
    <p v-if="best" class="summary">
      <span class="pill success">最佳 {{ score(best) }}</span>
      <span v-for="(value, key) in best.values" :key="key" class="mono">{{ paramLabel(key, report.algo) }} = {{ display(value) }}</span>
    </p>
    <p v-if="Object.keys(report.fixed || {}).length" class="fixed">
      固定参数
      <span v-for="(value, key) in report.fixed" :key="key" class="mono">{{ paramLabel(key, report.algo) }} = {{ display(value) }}</span>
    </p>
    <p class="muted">
      共 {{ ranked.length }} 组，失败 {{ ranked.filter(x => x.error).length }} 组。
      同分时优先验证集 AUC，再按候选顺序选择。
    </p>
    <p v-if="sameScore" class="tie">
      所有成功组合的验证集 {{ label }} 原始得分相同。
      <template v-if="report.metric !== 'auc'">在 0.5 分类阈值下，概率变化可能不会改变分类结果。可对照验证集 AUC。</template>
      <template v-if="report.algo === 'lr'">迭代次数只是上限，模型提前收敛后，提高上限不会改变结果。可尝试更小的 C 值。</template>
    </p>
    <EChart v-if="option" :option="option" :height="height" />
    <el-table :data="ranked" max-height="330" size="small">
      <el-table-column label="顺位" width="72">
        <template #default="{ row }">
          <span v-if="row.index === report.best" class="pill success">最佳</span>
          <span v-else>{{ row.rank ?? '失败' }}</span>
        </template>
      </el-table-column>
      <el-table-column v-for="key in keys" :key="key" :label="paramLabel(key, report.algo)" min-width="152">
        <template #default="{ row }">{{ display(row.values[key]) }}</template>
      </el-table-column>
      <el-table-column v-for="col in columns" :key="col.key" :label="col.title" :prop="col.key" min-width="124" sortable>
        <template #default="{ row }">{{ formatScore(row[col.key], col.key) }}</template>
      </el-table-column>
      <el-table-column prop="seconds" label="耗时 (s)" sortable width="110" />
      <el-table-column v-if="ranked.some(r => r.error)" label="失败原因" prop="error" min-width="240" />
    </el-table>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import EChart from './EChart.vue'
import { CHART, axisLabel, axisLine, splitLine, tooltipStyle } from '../utils/chart'
import { METRIC_LABEL } from '../utils/format'
import { paramLabel } from '../utils/paramLabels'
import { saveBlob } from '../utils/download'

const props = defineProps({ report: { type: Object, required: true } })
const label = computed(() => METRIC_LABEL[props.report.metric])
const keys = computed(() => Object.keys(props.report.trials[0].values))
const best = computed(() => props.report.trials.find(t => t.index === props.report.best))
const display = v => Array.isArray(v) ? '[' + v.join(', ') + ']' : String(v)
function formatScore(value, key = 'valid') {
  const metric = ['valid', 'train'].includes(key) ? props.report.metric : key
  return value?.toFixed(metric === 'auc' ? 8 : 4) ?? '—'
}
const score = t => formatScore(t.metrics.valid[props.report.metric])
const columns = computed(() => [
  { key: 'train', title: '训练 ' + label.value },
  { key: 'valid', title: '验证 ' + label.value },
  ...['accuracy', 'precision', 'recall', 'f1', 'auc', 'mcc'].filter(k => k !== props.report.metric)
    .map(key => ({ key, title: '验证 ' + METRIC_LABEL[key] }))
])
const ranked = computed(() => props.report.trials.map(t => ({
  ...t, ...t.metrics?.valid, train: t.metrics?.train[props.report.metric], valid: t.metrics?.valid[props.report.metric]
})).sort((a, b) => (b.valid ?? -2) - (a.valid ?? -2) || (b.auc ?? -1) - (a.auc ?? -1) || a.index - b.index)
  .map((t, i) => ({ ...t, rank: t.error ? null : i + 1 })))
const sameScore = computed(() => {
  const valid = ranked.value.filter(t => !t.error)
  return valid.length > 1 && valid.every(t => t.valid === valid[0].valid)
})

function axisValues(key) {
  const values = [...new Set(props.report.trials.map(t => display(t.values[key])))]
  return values.every(v => Number.isFinite(Number(v))) ? values.sort((a, b) => a - b) : values
}
const height = computed(() => keys.value.length === 2
  ? Math.min(640, Math.max(300, axisValues(keys.value[1]).length * 34 + 110)) + 'px' : '280px')
const option = computed(() => {
  if (!best.value || keys.value.length > 2) return null
  const [x, y] = keys.value
  const xs = axisValues(x)
  const metric = props.report.metric
  const axis = { type: 'category', axisLabel, axisLine, nameTextStyle: { color: CHART.ink } }
  const base = {
    grid: { top: 50, bottom: 52, left: 16, right: 28, containLabel: true },
    tooltip: { ...tooltipStyle, trigger: 'axis', renderMode: 'richText' },
    xAxis: { ...axis, data: xs, name: paramLabel(x, props.report.algo), nameLocation: 'middle', nameGap: 28 }
  }
  if (!y) {
    const byX = new Map(props.report.trials.map(t => [display(t.values[x]), t]))
    return {
      ...base,
      legend: { top: 5, textStyle: { color: CHART.ink } },
      yAxis: { type: 'value', scale: true, axisLabel, splitLine },
      series: ['train', 'valid'].map((part, i) => ({
        type: 'line', name: (i ? '验证 ' : '训练 ') + label.value,
        color: i ? CHART.green : CHART.accent,
        data: xs.map(v => byX.get(v).metrics?.[part][metric] ?? null),
        markPoint: i ? { symbol: 'diamond', symbolSize: 18, label: { show: false },
          data: [{ coord: [xs.indexOf(display(best.value.values[x])), best.value.metrics.valid[metric]] }] } : undefined
      }))
    }
  }
  const ys = axisValues(y)
  const data = ranked.value.filter(t => !t.error).map(t => ({
    value: [xs.indexOf(display(t.values[x])), ys.indexOf(display(t.values[y])), t.valid],
    itemStyle: t.rank === 1 ? { borderColor: CHART.green, borderWidth: 3 } : {}
  }))
  const scores = data.map(d => d.value[2])
  const min = Math.min(...scores)
  return {
    ...base,
    tooltip: { ...tooltipStyle, trigger: 'item', renderMode: 'richText',
      formatter: ({ value: [a,b,v] }) => paramLabel(x, props.report.algo) + '=' + xs[a] + '\n' + paramLabel(y, props.report.algo) + '=' + ys[b] + '\n' + label.value + ' ' + formatScore(v) },
    yAxis: { ...axis, name: paramLabel(y, props.report.algo), nameLocation: 'end', nameTextStyle: { align: 'left', color: CHART.ink }, data: ys },
    visualMap: { show: false, min, max: Math.max(min + 1e-9, ...scores), inRange: { color: [CHART.rule, '#3955ac'] } },
    series: [{ type: 'heatmap', data, label: { show: xs.length <= 10 && ys.length <= 16, color: '#fff',
      formatter: p => p.value[2].toFixed(4) } }]
  }
})

function download() {
  const fields = ['rank', 'index', ...keys.value, ...Object.keys(props.report.fixed || {}), ...columns.value.map(c => c.key), 'seconds', 'error']
  const csv = [fields.map(k => ['train','valid'].includes(k) ? k + '_' + props.report.metric : k),
    ...ranked.value.map(t => fields.map(k => t.values[k] ?? props.report.fixed?.[k] ?? t[k] ?? ''))]
  const text = csv.map(row => row.map(v => '"' + display(v).replaceAll('"', '""') + '"').join(',')).join('\r\n')
  saveBlob({ headers: {}, data: '\ufeff' + text }, props.report.algo + '-tuning.csv')
}
</script>

<style scoped>
.tuning { min-width: 0; }
.tie { border-left: 3px solid var(--accent); background: var(--surface-2); padding: 10px 14px; line-height: 1.7; font-size: 13px; }
.fixed { color: var(--text-muted); font-size: 12px; }
.summary, .fixed { display: flex; align-items: center; flex-wrap: wrap; gap: 14px; margin: 12px 0 6px; }
.muted { margin-bottom: 12px; font-size: 12px; }
</style>

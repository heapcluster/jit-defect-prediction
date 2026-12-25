<template>
  <div class="stack">
    <PageHeader title="模型训练" subtitle="选择数据与算法，切分训练 / 验证 / 测试并对比模型">
      <template #actions>
        <el-button @click="confirmReset">重置</el-button>
      </template>
    </PageHeader>

    <div v-if="page.syncError" class="pill warning">进度未同步：{{ page.syncError }}</div>

    <SectionCard index="01" title="选择数据" description="收集 / 清洗 / 导入清洗结果，或符合字段契约的文件">
      <DataSourcePicker
        ref="pickerRef"
        :datasets="datasets"
        :import-api="trainApi.importFile"
        :precheck-api="trainApi.precheck"
        mode="train"
        :disabled="running"
        :initial-source="state.source"
        :initial-info="state.sourceInfo"
        @update:model-value="onSource"
        @validated="onValidated"
      />
    </SectionCard>

    <SectionCard index="02" title="选择算法" description="只列当前模型线的算法，默认全部不勾选" :disabled="!state.sourceInfo">
      <AlgorithmEditor
        v-if="algorithms.length"
        v-model="state.algorithms"
        :algorithms="algorithms"
        :disabled="running"
      />
      <p v-else class="hint">选择数据源后，这里会按模型线列出可训练算法。</p>
      <div v-if="state.algorithms.some(a => a.rules)" class="tune-settings">
        <strong>网格搜索</strong>
        <span>寻优指标</span>
        <el-select v-model="state.metric" :disabled="running" style="width: 135px" aria-label="寻优指标">
          <el-option v-for="key in METRICS" :key="key" :label="METRIC_LABEL[key]" :value="key" />
        </el-select>
        <span class="muted">每种算法保留验证集得分最高的模型。所有组合使用相同切分，测试集仅用于后续评估。</span>
      </div>
      <p v-if="selectedCount" class="estimate">
        已选 {{ selectedCount }} 个算法 · {{ invalidPlan ? '请检查参数' : '共训练 ' + totalTrials + ' 次' }}
      </p>
      <p v-if="totalTrials > 256" class="form-error">单次任务最多训练 256 次，请缩小范围。</p>
      <p v-else-if="totalTrials > 20" class="warn-box">组合较多，训练可能耗时较长。可减少候选值或增大步长。</p>
      <div v-if="algoError" class="form-error">{{ algoError }}</div>
    </SectionCard>

    <SectionCard index="03" title="切分数据" description="时间序按提交时间升序，比例固定随机种子 42" :disabled="!state.sourceInfo">
      <div class="split">
        <div class="seg">
          <button
            v-for="item in SPLIT_MODES"
            :key="item.value"
            type="button"
            class="seg-item"
            :class="{ active: state.split.mode === item.value }"
            :disabled="running"
            @click="state.split.mode = item.value"
          >
            {{ item.label }}
          </button>
        </div>
        <div class="ratio-row">
          <label class="ratio">训练 <el-input-number v-model="state.split.ratios.train" :min="1" :max="98" :controls="false" :disabled="running" /><span class="pct">%</span></label>
          <label class="ratio">验证 <el-input-number v-model="state.split.ratios.valid" :min="1" :max="98" :controls="false" :disabled="running" /><span class="pct">%</span></label>
          <label class="ratio">测试 <el-input-number v-model="state.split.ratios.test" :min="1" :max="98" :controls="false" :disabled="running" /><span class="pct">%</span></label>
          <span class="ratio-total" :class="ratioTotal === 100 ? 'ok' : 'bad'">合计 {{ ratioTotal }}%</span>
        </div>
        <div class="preview">
          <span>预览</span>
          <template v-if="preview">
            <strong v-for="name in SEGMENT_NAMES" :key="name" class="segment-text">
              {{ SEGMENT_LABEL[name] }} {{ preview.segments[name].rows }} 行，正 {{ preview.segments[name].pos }}，负 {{ preview.segments[name].neg }}
            </strong>
          </template>
          <span v-else-if="previewLoading" class="soft">计算中…</span>
          <span v-else class="soft">选择数据源后显示每段行数与正负样本数</span>
        </div>
        <p v-for="item in preview?.warnings || []" :key="item" class="form-warn">{{ item }}</p>
        <p v-if="previewError" class="form-error">{{ previewError }}</p>
        <p v-if="ratioTotal !== 100" class="form-error">三段比例必须为正且合计 100%。</p>
      </div>
    </SectionCard>

    <SectionCard index="04" title="执行训练" description="运行中锁定上游；单个算法失败不阻断其余算法">
      <div v-if="job">
        <JobPanel
          :job="displayJob"
          :elapsed="elapsed"
          :progress="progress"
          :is-running="isRunning"
          :is-success="isSuccess"
          :is-failed="isFailed"
          @cancel="cancelJob"
        />
        <el-table v-if="algorithmStatus.length" :data="algorithmStatus" size="small" class="job-table">
          <el-table-column prop="algo" label="算法" width="120" />
          <el-table-column prop="state" label="状态" width="120">
            <template #default="{ row }">
              <span class="pill" :class="row.failed ? 'danger' : row.done ? 'success' : row.running ? 'warning' : ''">
                {{ row.failed ? '失败' : row.done ? '完成' : row.running ? '运行中' : '等待' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="count" label="训练次数" width="105" />
          <el-table-column prop="stage" label="阶段" />
        </el-table>
      </div>
      <div v-else class="muted">开始训练后，这里显示进度、当前模型与耗时。</div>
      <template #footer>
        <span class="muted">已选 {{ selectedCount }} 个算法，预计训练 {{ totalTrials }} 次，当前模型线 {{ lineLabel }}</span>
        <el-button type="primary" :disabled="!canRun" :loading="starting" @click="startTrain">开始训练</el-button>
      </template>
    </SectionCard>

    <SectionCard v-if="result" index="05" title="训练结果总览" description="横向比较各模型的最终表现，每种算法只展示一组入选参数的结果。">
      <template #aside>
        <span class="kv-row">
          <span class="kv"><em>训练</em><b>{{ result.split_counts?.train ?? 0 }}</b></span>
          <span class="kv"><em>验证</em><b>{{ result.split_counts?.valid ?? 0 }}</b></span>
          <span class="kv"><em>测试</em><b>{{ result.split_counts?.test ?? 0 }}</b></span>
        </span>
      </template>

      <div v-if="result.warnings?.length" class="warn-box">
        <p v-for="item in result.warnings" :key="item">{{ item }}</p>
      </div>

      <div class="result-grid">
        <div class="table-wrap">
          <el-table :data="successModels" size="small">
            <el-table-column prop="model_name" label="模型" min-width="170" show-overflow-tooltip>
              <template #default="{ row }"><span class="mono">{{ row.model_name }}</span></template>
            </el-table-column>
            <el-table-column v-for="metric in metrics" :key="metric" :label="METRIC_LABEL[metric]" align="center">
              <el-table-column label="训练" align="right" width="84">
                <template #default="{ row }">{{ formatPercent(row.metrics?.train?.[metric]) }}</template>
              </el-table-column>
              <el-table-column label="验证" align="right" width="84">
                <template #default="{ row }">{{ formatPercent(row.metrics?.valid?.[metric]) }}</template>
              </el-table-column>
            </el-table-column>
          </el-table>
          <div v-if="result.failed?.length" class="failed">
            <div v-for="item in result.failed" :key="item.algo" class="failed-item">
              <span class="pill danger">{{ item.algo }}</span>
              <span class="muted">{{ item.reason }}</span>
            </div>          </div>
        </div>

        <div class="chart-panel">
          <div class="row wrap">
            <el-select v-if="chartType === 'bar'" v-model="chartMetric" size="small" style="width: 140px">
              <el-option v-for="metric in metrics" :key="metric" :label="METRIC_LABEL[metric]" :value="metric" />
            </el-select>
            <div class="seg">
              <button
                v-for="item in CHART_TYPES"
                :key="item.value"
                type="button"
                class="seg-item"
                :class="{ active: chartType === item.value }"
                @click="chartType = item.value"
              >
                {{ item.label }}
              </button>
            </div>
          </div>
          <EChart :option="chartType === 'bar' ? barOption : radarOption" height="300px" />
        </div>
      </div>

    </SectionCard>

    <SectionCard
      v-if="result?.tuning?.length"
      index="06"
      title="单模型寻优详情"
      description="切换算法，查看同一模型在不同参数组合下的验证得分。"
    >
      <div class="row wrap tuning-tabs">
        <el-button
          v-for="report in result.tuning"
          :key="report.algo"
          :type="activeReport.algo === report.algo ? 'primary' : 'default'"
          :aria-pressed="activeReport.algo === report.algo"
          @click="selectedReport = report.algo"
        >
          {{ report.algo.toUpperCase() }} · {{ report.trials.length }} 组
        </el-button>
      </div>
      <TuningChart :key="activeReport.algo" :report="activeReport" />
    </SectionCard>

    <SectionCard v-if="result" :index="result.tuning?.length ? '07' : '06'" title="保存模型与测试集">
      <div class="model-cards">
        <article v-for="item in successModels" :key="item.model_name" class="model-card">
          <div class="row-between">
            <strong class="mono">{{ item.model_name }}</strong>
            <el-checkbox
              :model-value="state.selectedModels.includes(item.model_name)"
              :disabled="state.savedModels.includes(item.model_name)"
              @change="toggleSave(item.model_name)"
            >
              保存
            </el-checkbox>
          </div>
          <div class="kv-row model-meta">
            <span class="kv"><em>模型线</em><b>{{ LINE[result.line] || result.line }}</b></span>
            <span class="kv"><em>算法</em><b>{{ item.algo }}</b></span>
            <span class="kv"><em>验证 {{ METRIC_LABEL[modelMetric(item)] }}</em><b>{{ formatPercent(item.metrics?.valid?.[modelMetric(item)]) }}</b></span>
            <span class="kv"><em>格式</em><b>{{ item.format }}</b></span>
          </div>
          <div class="row-between">
            <span class="soft">训练 / 验证已生成</span>
            <el-button size="small" @click="downloadModel(item.model_name)">下载模型文件</el-button>
          </div>
          <span v-if="state.savedModels.includes(item.model_name)" class="pill success">已保存</span>
        </article>
      </div>

      <div v-if="result.test_set" class="test-set">
        <div class="row-between wrap">
          <div>
            <strong>测试集</strong>
            <div class="kv-row">
              <span class="kv"><em>样本</em><b>{{ result.test_set.rows }}</b></span>
              <span class="kv"><em>正</em><b class="danger">{{ result.test_set.pos }}</b></span>
              <span class="kv"><em>负</em><b>{{ result.test_set.neg }}</b></span>
            </div>
          </div>
          <div class="row wrap">
            <el-input v-model="state.testName" placeholder="测试集名称" style="width: 220px" :disabled="state.testSaved" />
            <el-button size="small" @click="exportTest('csv')">导出 CSV</el-button>
            <el-button size="small" @click="exportTest('excel')">导出 Excel</el-button>
            <el-checkbox v-model="state.saveTest" :disabled="state.testSaved">保存测试集</el-checkbox>
            <span v-if="state.testSaved" class="pill success">已保存</span>
          </div>
        </div>
      </div>

      <template #footer>
        <span class="muted">保存只复制当前产物；已保存的模型与测试集不会重复创建。</span>
        <el-button type="primary" :loading="saving" :disabled="!hasSelection" @click="saveAssets">保存选中资产</el-button>
      </template>
    </SectionCard>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import JobPanel from '../components/JobPanel.vue'
import DataSourcePicker from '../components/DataSourcePicker.vue'
import AlgorithmEditor from '../components/AlgorithmEditor.vue'
import TuningChart from '../components/TuningChart.vue'
import { trainingStage } from '../utils/paramLabels'
import { plan } from '../utils/tuning'
import EChart from '../components/EChart.vue'
import { listDatasets } from '../api/datasets'
import { listAlgorithms } from '../api/storage'
import * as trainApi from '../api/train'
import { getJob } from '../api/jobs'
import { humanError, LINE, METRIC_LABEL, formatPercent, jobName } from '../utils/format'
import { saveBlob } from '../utils/download'
import { CHART } from '../utils/chart'
import { useJob } from '../composables/useJob'
import { usePageState } from '../composables/usePageState'

const METRICS = ['accuracy', 'precision', 'recall', 'f1', 'auc', 'mcc']
const SEGMENT_NAMES = ['train', 'valid', 'test']
const SEGMENT_LABEL = { train: '训练', valid: '验证', test: '测试' }
const SPLIT_MODES = [
  { value: 'time', label: '时间序' },
  { value: 'random', label: '随机比例' }
]
const CHART_TYPES = [
  { value: 'bar', label: '柱状图' },
  { value: 'radar', label: '雷达图' }
]

function defaults() {
  return {
    step: 1,
    source: null,
    sourceInfo: null,
    algorithms: [],
    metric: 'f1',
    split: { mode: 'time', ratios: { train: 70, valid: 15, test: 15 } },
    job_id: null,
    result_ref: null,
    selectedModels: [],
    savedModels: [],
    saveTest: false,
    testName: '',
    testSaved: false
  }
}

const page = usePageState('train', defaults)
const state = page.state
const datasets = ref([])
const algorithms = ref([])
const algoError = ref('')
const pickerRef = ref(null)
const starting = ref(false)
const saving = ref(false)
const chartMetric = ref('f1')
const chartType = ref('bar')
const result = ref(null)
const preview = ref(null)
const previewLoading = ref(false)
const previewError = ref('')
let previewTimer = null

const { job, elapsed, progress, isRunning, isSuccess, isFailed, track, adopt, cancel, reset: resetJob } = useJob()

const metrics = computed(() => {
  const model = successModels.value[0]
  if (!model) return METRICS
  const keys = Object.keys(model.metrics?.valid || model.metrics?.train || {})
  return keys.length ? keys : METRICS
})

const running = computed(() => isRunning.value)
const lineLabel = computed(() => LINE[state.sourceInfo?.line] || '—')
const selectedReport = ref('')
const activeReport = computed(() => result.value?.tuning?.find(r => r.algo === selectedReport.value) || result.value?.tuning?.[0])
const displayJob = computed(() => job.value && { ...job.value, current_stage: trainingStage(job.value.current_stage) })
const selectedCount = computed(() => state.algorithms.length)
const ratioTotal = computed(() => {
  const ratios = state.split.ratios
  return Number(ratios.train || 0) + Number(ratios.valid || 0) + Number(ratios.test || 0)
})
const plans = computed(() => state.algorithms.map(plan))
const totalTrials = computed(() => plans.value.reduce((n, p) => n + p.count, 0))
const invalidPlan = computed(() => plans.value.some(p => p.error))
const canRun = computed(() =>
  !invalidPlan.value && totalTrials.value <= 256 &&
  state.source && state.sourceInfo && state.algorithms.length > 0 && ratioTotal.value === 100 && !running.value && !starting.value
)
function modelMetric(item) {
  return result.value?.tuning?.find(report => report.algo === item.algo)?.metric || 'f1'
}
const successModels = computed(() => (result.value?.models || []).filter((item) => item.status === 'success'))
const hasSelection = computed(() =>
  (state.saveTest && state.testName.trim() && !state.testSaved) ||
  state.selectedModels.some((name) => !state.savedModels.includes(name))
)
const algorithmStatus = computed(() => {
  if (!job.value) return []
  const done = job.value.done || 0
  let offset = 0
  const submitted = job.value.params?.algorithms || plans.value.map(p => p.payload).filter(Boolean)
  return submitted.map(item => {
    const total = Object.values(item.grid || {}).reduce((n, v) => n * v.length, 1)
    const completed = Math.max(0, Math.min(total, done - offset))
    const active = isRunning.value && done >= offset && completed < total
    offset += total
    const report = result.value?.tuning?.find(r => r.algo === item.algo)
    const best = report?.trials.find(t => t.index === report.best)
    const final = best ? '最佳 ' + METRIC_LABEL[report.metric] + ' ' + best.metrics.valid[report.metric].toFixed(4) : ''
    return {
      algo: item.algo, count: completed + ' / ' + total, done: completed === total,
      failed: result.value?.failed?.some(x => x.algo === item.algo),
      running: active, stage: active ? displayJob.value.current_stage : final
    }
  })
})

const barOption = computed(() => {
  const names = successModels.value.map((item) => item.algo)
  return {
    grid: { left: 40, right: 18, top: 40, bottom: 30 },
    tooltip: { trigger: 'axis' },
    legend: { data: ['训练', '验证'], top: 6 },
    xAxis: { type: 'category', data: names, axisLine: { lineStyle: { color: CHART.ruleStrong } }, axisLabel: { color: CHART.muted, fontSize: 12 } },
    yAxis: { type: 'value', min: 0, max: 1, splitLine: { lineStyle: { color: CHART.rule } }, axisLabel: { color: CHART.muted, fontSize: 12 } },
    series: [
      {
        name: '训练',
        type: 'bar',
        data: successModels.value.map((item) => item.metrics?.train?.[chartMetric.value] ?? null),
        itemStyle: { color: CHART.accent, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 26
      },
      {
        name: '验证',
        type: 'bar',
        data: successModels.value.map((item) => item.metrics?.valid?.[chartMetric.value] ?? null),
        itemStyle: { color: CHART.green, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 26
      }
    ]
  }
})

const radarOption = computed(() => {
  const indicators = ['precision', 'recall', 'f1', 'auc', 'mcc'].map((key) => ({ name: METRIC_LABEL[key], max: 1 }))
  return {
    tooltip: {},
    legend: { bottom: 0, type: 'scroll', textStyle: { color: CHART.muted } },
    radar: {
      indicator: indicators,
      radius: '62%',
      splitLine: { lineStyle: { color: CHART.rule } },
      splitArea: { areaStyle: { color: ['rgba(255,255,255,0.02)', 'transparent'] } },
      axisLine: { lineStyle: { color: CHART.rule } },
      axisName: { color: CHART.muted, fontSize: 12 }
    },
    series: [{
      type: 'radar',
      data: successModels.value.map((item, index) => ({
        name: item.algo,
        value: ['precision', 'recall', 'f1', 'auc', 'mcc'].map((key) => item.metrics?.valid?.[key] ?? 0),
        areaStyle: { opacity: 0.08 },
        lineStyle: { width: 1.5, color: CHART.series[index % CHART.series.length] }
      }))
    }]
  }
})

function clearResult() {
  result.value = null
  state.job_id = null
  state.result_ref = null
}

function clearPreview() {
  clearTimeout(previewTimer)
  preview.value = null
  previewError.value = ''
  previewLoading.value = false
}

async function refreshPreview() {
  if (!state.source || !state.sourceInfo || ratioTotal.value !== 100) {
    clearPreview()
    return
  }
  previewLoading.value = true
  previewError.value = ''
  try {
    preview.value = await trainApi.splitPreview({ source: state.source, split: state.split })
  } catch (error) {
    preview.value = null
    previewError.value = humanError(error)
  } finally {
    previewLoading.value = false
  }
}

function schedulePreview() {
  clearTimeout(previewTimer)
  previewTimer = setTimeout(refreshPreview, 400)
}

watch(
  () => [state.split.mode, state.split.ratios.train, state.split.ratios.valid, state.split.ratios.test],
  schedulePreview
)

function onSource(value) {
  state.source = value
  if (!value) {
    state.sourceInfo = null
    clearResult()
    clearPreview()
    state.algorithms = []
    state.selectedModels = []
    state.savedModels = []
  }
}

async function onValidated(info) {
  state.sourceInfo = info
  clearResult()
  state.selectedModels = []
  state.savedModels = []
  state.testSaved = false
  state.saveTest = false
  if (!info) {
    state.algorithms = []
    algorithms.value = []
    state.testName = ''
    state.step = 1
    clearPreview()
    return
  }
  state.step = 2
  state.testName = ''
  state.algorithms = []
  await loadAlgorithms(info.line)
  await refreshPreview()
}

async function loadAlgorithms(line) {
  algoError.value = ''
  try {
    const data = await listAlgorithms({ line })
    algorithms.value = data.items
  } catch (error) {
    algoError.value = humanError(error)
    algorithms.value = []
  }
}

async function loadDatasets() {
  try {
    const data = await listDatasets({ scope: 'mine', page_size: 100 })
    datasets.value = data.items.filter((item) => ['git_repo', 'upload', 'clean'].includes(item.source_type))
  } catch (error) {
    datasets.value = []
  }
}

function toggleSave(name) {
  if (state.selectedModels.includes(name)) {
    state.selectedModels = state.selectedModels.filter((item) => item !== name)
  } else {
    state.selectedModels = [...state.selectedModels, name]
  }
}

async function startTrain() {
  if (!canRun.value) return
  starting.value = true
  clearResult()
  state.selectedModels = []
  state.savedModels = []
  state.testSaved = false
  state.step = 4
  try {
    const data = await trainApi.run({
      source: state.source,
      algorithms: plans.value.map(p => p.payload),
      metric: state.metric,
      split: state.split
    })
    state.job_id = data.job_id
    state.testName = jobName(state.sourceInfo?.label, data.job_id, 'test')
    track(data.job_id, data.total)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    starting.value = false
  }
}

async function cancelJob() {
  try {
    await ElMessageBox.confirm('确认取消训练？本轮结果将被丢弃，不可保存。', '取消训练', {
      type: 'warning',
      confirmButtonText: '取消训练',
      cancelButtonText: '继续等待'
    })
    await cancel()
    clearResult()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(humanError(error))
  }
}

async function loadResult(jobId) {
  const data = await trainApi.getResult(jobId)
  result.value = data
  state.job_id = jobId
  state.result_ref = { job_id: jobId, kind: 'train' }
  state.step = 5
  if (!state.testName) state.testName = data.test_set?.name || `test-${jobId.slice(4, 12)}`
}

watch(
  () => job.value?.status,
  async (value) => {
    if (value === 'success' && job.value?.job_id) {
      try {
        await loadResult(job.value.job_id)
      } catch (error) {
        ElMessage.error(humanError(error))
      }
    }
    if (value === 'failed' && job.value?.error_message) ElMessage.error(job.value.error_message)
    if (value === 'cancelled') {
      clearResult()
    }
  }
)

async function downloadModel(name) {
  if (!state.job_id) return
  try {
    const response = await trainApi.downloadOutput(state.job_id, name)
    saveBlob(response, `${name}.${name.includes('dnn') || name.includes('tabnet') ? 'pt' : 'pkl'}`)
  } catch (error) {
    ElMessage.error(humanError(error))
  }
}

async function exportTest(format) {
  if (!state.job_id) return
  try {
    const response = await trainApi.exportTestSet(state.job_id, {
      filename: state.testName.trim() || `test-${state.job_id.slice(4, 12)}`,
      format
    })
    saveBlob(response, `${state.testName.trim() || 'test'}.${format === 'excel' ? 'xlsx' : 'csv'}`)
  } catch (error) {
    ElMessage.error(humanError(error))
  }
}

async function saveAssets() {
  if (!state.job_id) return
  saving.value = true
  try {
    const data = await trainApi.saveAssets({
      job_id: state.job_id,
      model_names: state.selectedModels,
      save_test: state.saveTest,
      test_name: state.testName
    })
    state.savedModels = Array.from(new Set([...state.savedModels, ...(data.saved_models || [])]))
    if (data.test_dataset_id) state.testSaved = true
    ElMessage.success('资产已保存')
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    saving.value = false
  }
}

async function confirmReset() {
  try {
    await ElMessageBox.confirm('重置会清空本页进度与未保存模型，已保存资产不受影响。', '重置页面', {
      type: 'warning',
      confirmButtonText: '重置',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  resetJob()
  pickerRef.value?.reset()
  algorithms.value = []
  await page.reset()
}

async function restore() {
  if (state.sourceInfo?.line && !algorithms.value.length) await loadAlgorithms(state.sourceInfo.line)
  if (state.source && state.sourceInfo) await refreshPreview()
  const jobId = state.result_ref?.job_id || state.job_id
  if (!jobId) return
  try {
    const data = await getJob(jobId)
    if (data.status === 'success') {
      job.value = data
      await loadResult(jobId)
    } else if (['queued', 'running'].includes(data.status)) {
      state.job_id = jobId
      adopt(data)
    } else {
      clearResult()
    }
  } catch (error) {
    clearResult()
  }
}

onMounted(async () => {
  await page.ready
  await loadDatasets()
  await restore()
})
</script>

<style scoped>
.tune-settings { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; padding-top: 18px; }
.estimate { margin: 12px 0 0; color: var(--text); font-variant-numeric: tabular-nums; }
.split {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.ratio-row {
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}

.ratio {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12.5px;
  font-weight: 400;
  color: var(--text-muted);
}

.ratio :deep(.el-input-number) {
  width: 72px;
}

.ratio :deep(.el-input__inner) {
  text-align: right;
}

.pct {
  font-size: 12px;
  color: var(--text-soft);
}

.ratio-total {
  font-size: 12.5px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.ratio-total.ok {
  color: var(--success);
}

.ratio-total.bad {
  color: var(--danger);
}

.preview {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 10px 12px;
  border-radius: 5px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  font-size: 12.5px;
  color: var(--text-muted);
}

.preview strong {
  color: var(--text);
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

.form-error {
  color: var(--danger);
  font-size: 12.5px;
}

.form-warn {
  color: var(--warning);
  font-size: 12.5px;
}

.warn-box {
  margin-bottom: 12px;
  padding: 10px 12px;
  border-radius: 5px;
  background: var(--warning-soft);
  border: 1px solid rgba(215, 186, 125, 0.28);
  color: var(--warning);
  font-size: 12.5px;
}

.warn-box p + p {
  margin-top: 4px;
}

.job-table {
  margin-top: 12px;
}

.tuning-tabs { margin-bottom: 18px; }
.tuning-tabs .el-button { margin-left: 0; }
.result-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.75fr);
  gap: 16px;
}

.table-wrap {
  overflow-x: auto;
}

.failed {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.failed-item {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 12.5px;
}

.chart-panel {
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 12px;
  background: var(--surface-2);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.model-cards {
  margin-top: 16px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 12px;
}

.model-card {
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 13px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  background: var(--surface-2);
}

.model-meta {
  gap: 2px 16px;
}

.test-set {
  margin-top: 16px;
  padding: 13px;
  border-radius: 6px;
  border: 1px solid var(--border);
  background: var(--surface-2);
}

@media (max-width: 900px) {
  .result-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

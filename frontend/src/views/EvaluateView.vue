<template>
  <div class="stack">
    <PageHeader title="模型评估" subtitle="对带标签的预测结果计算指标、生成图表并留存历史">
      <template #actions>
        <div class="seg" role="tablist">
          <button type="button" class="seg-item" :class="{ active: state.mode === 'new' }" role="tab" :aria-selected="state.mode === 'new'" @click="setMode('new')">
            新建评估
          </button>
          <button type="button" class="seg-item" :class="{ active: state.mode === 'history' }" role="tab" :aria-selected="state.mode === 'history'" @click="setMode('history')">
            历史评估
          </button>
        </div>
        <el-button text @click="confirmReset">重置</el-button>
      </template>
    </PageHeader>

    <div v-if="page.syncError" class="pill warning">进度未同步：{{ page.syncError }}</div>

    <template v-if="state.mode === 'new'">
      <SectionCard index="01" title="选择预测结果" description="每份结果对应一个模型，数据集和上传文件合计最多 5 个">
        <div class="row wrap">
          <el-select v-model="pending" multiple :multiple-limit="remaining" filterable collapse-tags placeholder="选择已保存的预测结果" :disabled="running || !remaining" style="width: 310px">
            <el-option v-for="item in predictionDatasets" :key="item.dataset_id" :label="item.name" :value="item.dataset_id"
              :disabled="state.sources.some(s => s.id === item.dataset_id)" />
          </el-select>
          <el-button :disabled="running || !pending.length" @click="addDatasets">添加所选</el-button>
          <input ref="fileInput" type="file" hidden multiple accept=".csv,.xlsx" @change="addFiles" />
          <el-button :disabled="running || !remaining" :loading="adding" @click="fileInput.click()">上传 CSV / Excel</el-button>
          <span class="muted">已添加 {{ state.sources.length }} / {{ MAX_MODELS }}</span>
          <el-button v-if="state.sources.length" text :disabled="running" @click="removeSource()">清空</el-button>
        </div>
        <p class="threshold-hint">文件需含真实标签 contains_bug（或 bug）和 risk_score。请用同一份测试集分别预测，提交哈希 commit_hash 和对应真实标签一致即可对比，行序不限。旧文件可手动填写模型显示名。</p>
        <el-table v-if="state.sources.length" :data="state.sources">
          <el-table-column label="模型显示名" min-width="190">
            <template #default="{ row }"><el-input v-model="row.display_name" maxlength="128" :disabled="running" @change="resetResult" /></template>
          </el-table-column>
          <el-table-column label="算法" min-width="110" show-overflow-tooltip>
            <template #default="{ row }">{{ row.algorithm || '未提供' }}</template>
          </el-table-column>
          <el-table-column label="来源" min-width="170" show-overflow-tooltip>
            <template #default="{ row }">{{ row.kind === 'file' ? '文件' : '数据集' }} · {{ row.label }}</template>
          </el-table-column>
          <el-table-column prop="sample_count" label="样本数" width="90" />
          <el-table-column prop="pos" label="真实缺陷" width="95" />
          <el-table-column width="76">
            <template #default="{ row }"><el-button link type="danger" :disabled="running" @click="removeSource(row)">移除</el-button></template>
          </el-table-column>
        </el-table>
        <p v-if="state.sources.length > MAX_MODELS" class="form-error">请移除多余的模型，最多保留 5 个。</p>
        <p v-if="invalidNames" class="form-error">请填写不同的模型显示名，以便区分结果。</p>
      </SectionCard>

      <SectionCard index="02" title="指标与分类阈值" description="至少选择 1 项；单类别数据不能计算 AUC / AP">
        <div class="metric-grid">
          <div v-for="item in METRIC_OPTIONS" :key="item.value" class="metric-item" :class="{ off: singleClass && item.optional }">
            <el-checkbox
              :model-value="state.metrics.includes(item.value)"
              :disabled="running || (singleClass && item.optional)"
              @change="(checked) => toggleMetric(item.value, checked)"
            >
              {{ item.label }}
            </el-checkbox>
            <span v-if="singleClass && item.optional" class="soft">单类别不可用</span>
            <p class="metric-hint">{{ item.hint }}</p>
          </div>
        </div>
        <p v-if="!state.metrics.length" class="form-error">至少选择一个指标。</p>

        <div class="threshold-row">
          <span class="field-label">分类阈值</span>
          <el-slider
            v-model="state.threshold"
            :min="0"
            :max="1"
            :step="0.01"
            :disabled="running"
            :marks="{ 0: '0', 0.5: '0.5', 1: '1' }"
          />
          <el-input-number
            v-model="state.threshold"
            :min="0"
            :max="1"
            :step="0.01"
            :precision="2"
            :controls="false"
            :disabled="running"
            style="width: 110px"
          />
          <span class="muted">概率 ≥ 分类阈值判为缺陷</span>
        </div>
        <p class="threshold-hint">所有模型统一按此阈值重新判定，忽略文件中的预测类别和原阈值。调高易漏报，调低易误报，不影响 AUC 和 AP。</p>
        <p v-if="!thresholdValid" class="form-error">分类阈值必须位于 0–1。</p>
      </SectionCard>

      <SectionCard index="03" title="执行评估" description="图表按勾选条件生成；运行中锁定输入">
        <template v-if="job">
          <JobPanel
            :job="job"
            :elapsed="elapsed"
            :progress="progress"
            :is-running="isRunning"
            :is-success="isSuccess"
            :is-failed="isFailed"
            @cancel="cancelJob"
          />
          <div v-if="isCancelled" class="form-error">任务已取消，本轮结果已丢弃。</div>
        </template>
        <div v-else class="muted">开始评估后，这里显示图表生成进度与耗时。</div>
        <template #footer>
          <span class="muted">{{ plannedFigureText }}</span>
          <el-button type="primary" :disabled="!canRun" :loading="starting" @click="startEvaluate">开始评估</el-button>
        </template>
      </SectionCard>

      <SectionCard v-if="result" index="04" title="评估结果" description="指标只显示本次勾选项；图表可单独下载">
        <template #aside>
          <span class="kv-row">
            <span class="kv"><em>分类阈值</em><b>{{ Number(result.threshold).toFixed(2) }}</b></span>
            <span class="kv"><em>当前模型样本</em><b>{{ activeResult.sample_count }} 行</b></span>
          </span>
        </template>

        <EvaluationComparison v-if="result.models" v-model="selected" :result="result" />
        <p v-else-if="result.model_label" class="muted">{{ result.model_label }} · {{ result.algorithm || '未提供算法' }}</p>
        <div class="result-grid">
          <el-table :data="metricRows" size="small" class="metric-table">
            <el-table-column prop="name" label="指标" width="140" />
            <el-table-column label="值" align="right">
              <template #default="{ row }">{{ formatPercent(row.value) }}</template>
            </el-table-column>
          </el-table>

          <div class="figure-grid">
            <figure v-for="fig in activeResult.figures" :key="fig.key || fig.type" class="figure-card">
              <figcaption>
                <strong>{{ FIGURE_LABEL[fig.type] || fig.type }}</strong>
                <div class="row">
                  <el-button link type="primary" :loading="downloadingFigure === (fig.key || fig.type)" @click="downloadFigure(fig.key || fig.type)">下载 PNG</el-button>
                </div>
              </figcaption>
              <div v-if="figureFailed[`r-${fig.key || fig.type}`]" class="figure-failed">
                <span>生成失败</span>
                <el-button size="small" @click="retryFigure(`r-${fig.key || fig.type}`)">重试</el-button>
              </div>
              <img
                v-else
                :src="`${fig.url}?v=${figureVersion}`"
                :alt="FIGURE_LABEL[fig.type] || fig.type"
                @error="figureFailed[`r-${fig.key || fig.type}`] = true"
              />
              <p v-if="FIGURE_HINT[fig.type]" class="figure-hint">{{ FIGURE_HINT[fig.type] }}</p>
            </figure>
          </div>
        </div>

        <div class="export-row">
          <el-input v-model="state.exportName" placeholder="导出文件名（不含扩展名）" style="max-width: 280px" />
          <el-button :loading="exporting" @click="exportAs('csv')">导出 CSV</el-button>
          <el-button :loading="exporting" @click="exportAs('excel')">导出 Excel</el-button>
        </div>

        <template #footer>
          <div class="row wrap grow">
            <span class="muted">保存后可在「历史评估」中查看；名称在同一用户内不可重复。</span>
            <el-input v-model="state.saveName" placeholder="评估名称" style="max-width: 260px" />
          </div>
          <div class="row">
            <span v-if="state.savedEvaluationId" class="pill success">已保存 {{ state.savedEvaluationId }}</span>
            <el-button type="primary" :loading="saving" :disabled="!canSave" @click="saveEvaluation">
              保存到评估历史
            </el-button>
          </div>
        </template>
      </SectionCard>
    </template>

    <template v-else>
      <SectionCard title="历史评估" description="按生成时间倒序；删除历史不影响预测结果数据集与模型">
        <template #aside>
          <el-input v-model="historyQuery" clearable placeholder="搜索名称" style="width: 190px" @keyup.enter="resetHistoryPage" @clear="resetHistoryPage" />
          <el-button size="small" :loading="history.loading" @click="resetHistoryPage">刷新</el-button>
        </template>

        <div v-if="history.error">
          <ErrorState :message="history.error" @retry="loadHistory" />
        </div>
        <EmptyState
          v-else-if="!history.loading && !history.items.length"
          title="还没有保存的评估"
          description="保存的评估会出现在这里，可重新查看指标与图表。"
        >
          <template #action>
            <el-button type="primary" @click="setMode('new')">新建评估</el-button>
          </template>
        </EmptyState>
        <template v-else>
          <el-table v-loading="history.loading" :data="history.items">
            <el-table-column prop="name" label="名称" min-width="180" show-overflow-tooltip />
            <el-table-column label="来源" min-width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ row.source_label || (row.source_kind === 'dataset' ? '数据集' : '外部文件') }}</template>
            </el-table-column>
            <el-table-column label="模型" min-width="170" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="mono">{{ row.model_label || (row.source_kind === 'file' ? '外部预测结果' : '—') }}</span>
              </template>
            </el-table-column>
            <el-table-column label="分类阈值" width="100" align="right">
              <template #default="{ row }">{{ Number(row.threshold).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column label="指标摘要" min-width="220" show-overflow-tooltip>
              <template #default="{ row }">{{ row.source_kind === 'comparison' ? '查看各模型指标' : summaryOf(row.metrics) }}</template>
            </el-table-column>
            <el-table-column label="生成时间" width="176">
              <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openHistory(row)">查看</el-button>
                <el-button link type="danger" @click="removeHistory(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div class="pager">
            <el-pagination
              v-model:current-page="history.page"
              :page-size="history.page_size"
              :total="history.total"
              layout="total, prev, pager, next"
              :hide-on-single-page="true"
              @current-change="loadHistory"
            />
          </div>
        </template>
      </SectionCard>
    </template>

    <el-drawer v-model="historyOpen" :title="historyDetail?.name || '评估详情'" :size="historyDetail?.models ? '88%' : '660px'" destroy-on-close>
      <div v-if="historyLoading" class="stack">
        <el-skeleton :rows="4" animated />
      </div>
      <ErrorState v-else-if="historyDetailError" :message="historyDetailError" @retry="loadHistoryDetail" />
      <div v-else-if="historyDetail" class="drawer stack">
        <div class="kv-row">
          <span class="kv"><em>来源</em><b>{{ historyDetail.models ? historyDetail.source_label : historyDetail.source_kind === 'dataset' ? '预测结果数据集' : '外部文件' }}</b></span>
          <span class="kv"><em>模型</em><b class="mono">{{ historyDetail.model_label || (historyDetail.source_kind === 'file' ? '外部预测结果' : '—') }}</b></span>
          <span class="kv"><em>分类阈值</em><b>{{ Number(historyDetail.threshold).toFixed(2) }}</b></span>
          <span class="kv"><em>当前模型样本</em><b>{{ activeHistory.sample_count }} 行</b></span>
          <span class="kv"><em>生成时间</em><b>{{ formatTime(historyDetail.created_at) }}</b></span>
        </div>

        <EvaluationComparison v-if="historyDetail.models" v-model="historySelected" :result="historyDetail" />
        <el-table :data="historyMetricRows" size="small">
          <el-table-column prop="name" label="指标" width="140" />
          <el-table-column label="值" align="right">
            <template #default="{ row }">{{ formatPercent(row.value) }}</template>
          </el-table-column>
        </el-table>

        <div class="figure-grid">
          <figure v-for="fig in activeHistory.figures" :key="fig.key || fig.type" class="figure-card">
            <figcaption>
              <strong>{{ FIGURE_LABEL[fig.type] || fig.type }}</strong>
              <el-button link type="primary" :loading="downloadingFigure === `h-${fig.key || fig.type}`" @click="downloadHistoryFigure(fig.key || fig.type)">下载 PNG</el-button>
            </figcaption>
            <div v-if="figureFailed[`h-${fig.key || fig.type}`]" class="figure-failed">
              <span>生成失败</span>
              <el-button size="small" @click="retryFigure(`h-${fig.key || fig.type}`)">重试</el-button>
            </div>
            <img
              v-else
              :src="`${historyFigureSrc(fig.key || fig.type)}?v=${figureVersion}`"
              :alt="FIGURE_LABEL[fig.type] || fig.type"
              @error="figureFailed[`h-${fig.key || fig.type}`] = true"
            />
            <p v-if="FIGURE_HINT[fig.type]" class="figure-hint">{{ FIGURE_HINT[fig.type] }}</p>
          </figure>
        </div>

        <div class="export-row">
          <span class="muted">只读详情，可重新导出，不可重新计算。</span>
          <el-button :loading="exporting" @click="exportHistoryAs('csv')">导出 CSV</el-button>
          <el-button :loading="exporting" @click="exportHistoryAs('excel')">导出 Excel</el-button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import JobPanel from '../components/JobPanel.vue'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import EvaluationComparison from '../components/EvaluationComparison.vue'
import { listDatasets } from '../api/datasets'
import { getJob } from '../api/jobs'
import * as evaluateApi from '../api/evaluate'
import { humanError, formatTime, formatPercent, shortId, METRIC_LABEL, FIGURE_LABEL } from '../utils/format'
import { saveBlob } from '../utils/download'
import { useJob } from '../composables/useJob'
import { usePageState } from '../composables/usePageState'

const FIGURE_HINT = {
  threshold: '观察阈值变化时精确率、召回率与 F1 的取舍，虚线为本次分类阈值',
  distribution: '按真实正常与缺陷分组统计概率分布，虚线为本次分类阈值',
  calibration: '曲线越接近对角线，概率越接近实际缺陷比例；样本少时仅供参考'
}

const METRIC_OPTIONS = [
  { value: 'accuracy', label: '准确率', hint: '猜对的占全部比例，缺陷少时会虚高' },
  { value: 'precision', label: '精确率', hint: '说“有缺陷”的里面，真有缺陷的占多少' },
  { value: 'recall', label: '召回率', hint: '真有缺陷的里面，抓出了多少' },
  { value: 'f1', label: 'F1', hint: '精确率和召回率的折中' },
  { value: 'auc', label: 'AUC', optional: true, hint: '把缺陷排在正常前面的能力，不看阈值，0.5 是瞎猜' },
  { value: 'ap', label: 'AP', optional: true, hint: '缺陷很少时的排序能力，更看重排前面的' },
  { value: 'mcc', label: 'MCC', hint: '猜对猜错都算的综合分，类别不平衡时比准确率靠谱' }
]

function defaults() {
  return {
    mode: 'new',
    step: 1,
    source: null,
    sourceInfo: null,
    sources: [],
    metrics: ['accuracy', 'precision', 'recall', 'f1', 'auc', 'ap'],
    threshold: 0.5,
    job_id: null,
    result_ref: null,
    exportName: '',
    saveName: '',
    savedName: '',
    savedEvaluationId: null
  }
}

const page = usePageState('evaluate', defaults)
const state = page.state
const predictionDatasets = ref([])
const MAX_MODELS = 5
const remaining = computed(() => Math.max(0, MAX_MODELS - state.sources.length))
const pending = ref([])
const adding = ref(false)
const fileInput = ref(null)
const selected = ref(0)
const historySelected = ref(0)
const activeResult = computed(() => result.value?.models?.[selected.value] || result.value)
const activeHistory = computed(() => historyDetail.value?.models?.[historySelected.value] || historyDetail.value)
const starting = ref(false)
const exporting = ref(false)
const saving = ref(false)
const result = ref(null)
const figureVersion = ref(0)
const figureFailed = reactive({})
const downloadingFigure = ref('')

const history = reactive({ items: [], total: 0, page: 1, page_size: 20, loading: false, error: '' })
const historyQuery = ref('')
const historyOpen = ref(false)
const historyLoading = ref(false)
const historyDetailError = ref('')
const historyDetail = ref(null)
const activeHistoryId = ref('')

const { job, elapsed, progress, isRunning, isSuccess, isFailed, isCancelled, track, adopt, cancel, reset: resetJob } = useJob()

const running = computed(() => isRunning.value || adding.value || starting.value)
const thresholdValid = computed(() => {
  if (state.threshold == null) return false
  const value = Number(state.threshold)
  return Number.isFinite(value) && value >= 0 && value <= 1
})
const singleClass = computed(() => state.sources.some(item => !Number(item.pos) || !Number(item.neg)))
const invalidNames = computed(() => {
  const names = state.sources.map(item => item.display_name.trim())
  return names.includes('') || new Set(names).size !== names.length
})
const canRun = computed(() =>
  Boolean(state.sources.length && state.sources.length <= MAX_MODELS && !invalidNames.value && state.metrics.length && thresholdValid.value && !running.value)
)
const canSave = computed(() => {
  const name = state.saveName.trim()
  return Boolean(name) && name !== state.savedName
})
const plannedFigureText = computed(() => {
  if (!state.metrics.length) return '选择指标后将生成对应图表。'
  const figures = ['bar', 'threshold', 'distribution', 'calibration']
  if (state.metrics.includes('auc')) figures.push('roc')
  if (state.metrics.includes('ap')) figures.push('pr')
  if (state.metrics.some((item) => ['accuracy', 'precision', 'recall', 'f1', 'mcc'].includes(item))) figures.push('confusion')
  return `预计生成 ${figures.length * (state.sources.length || 1)} 张图`
})
const metricRows = computed(() =>
  Object.entries(activeResult.value?.metrics || {}).map(([key, value]) => ({
    name: METRIC_LABEL[key] || key,
    value
  }))
)
const historyMetricRows = computed(() =>
  Object.entries(activeHistory.value?.metrics || {}).map(([key, value]) => ({
    name: METRIC_LABEL[key] || key,
    value
  }))
)

function summaryOf(metrics) {
  const entries = Object.entries(metrics || {}).slice(0, 3)
  if (!entries.length) return '—'
  return entries.map(([key, value]) => `${METRIC_LABEL[key] || key} ${formatPercent(value)}`).join('，')
}

function normalizeMetrics() {
  if (!singleClass.value) return
  state.metrics = state.metrics.filter((item) => !['auc', 'ap'].includes(item))
}

function toggleMetric(value, checked) {
  if (checked) {
    if (!state.metrics.includes(value)) state.metrics = [...state.metrics, value]
  } else {
    state.metrics = state.metrics.filter((item) => item !== value)
  }
}

function setMode(mode) {
  state.mode = mode
  if (mode === 'history') loadHistory()
}

async function loadDatasets() {
  try {
    const items = []
    for (let page = 1; ; page++) {
      const data = await listDatasets({ scope: 'mine', page, page_size: 100 })
      items.push(...(data.items || []))
      if (!data.items?.length || items.length >= (data.total || 0)) break
    }
    predictionDatasets.value = items.filter(item => item.source_type === 'prediction')
  } catch (error) {
    predictionDatasets.value = []
    ElMessage.error(humanError(error))
  }
}

function resetResult() {
  result.value = null
  state.result_ref = null
  state.job_id = null
  state.savedEvaluationId = null
  state.savedName = ''
  state.exportName = ''
  state.saveName = ''
  Object.keys(figureFailed).forEach((key) => delete figureFailed[key])
}

function appendSource(kind, id, label, info) {
  const base = (info.model_label || label || id).slice(0, 120)
  let display = base
  let index = 2
  while (state.sources.some(item => item.display_name === display)) display = base + ' (' + index++ + ')'
  state.sources.push({ kind, id, label, display_name: display, algorithm: info.algorithm,
    sample_count: info.sample_count, pos: info.pos, neg: info.neg })
}

function removeSource(row) {
  pending.value = []
  state.sources = row ? state.sources.filter(item => item.id !== row.id) : []
  resetResult()
}

async function addBatch(items, kind) {
  const slots = remaining.value - pending.value.length
  if (items.length > slots) {
    ElMessage.warning(`最多评估 ${MAX_MODELS} 个模型，还能添加 ${slots} 个。请重新选择。`)
    return
  }
  adding.value = true
  try {
    for (const item of items) {
      try {
        const info = kind === 'file' ? await evaluateApi.importFile(item) : await evaluateApi.precheck(item.dataset_id)
        appendSource(kind, info.file_id || item.dataset_id, item.name, info)
        resetResult()
      } catch (error) {
        ElMessage.error(item.name + ' · ' + humanError(error))
      }
    }
    normalizeMetrics()
  } finally {
    adding.value = false
  }
}

function addDatasets() {
  const items = predictionDatasets.value.filter(item => pending.value.includes(item.dataset_id))
  pending.value = []
  return addBatch(items, 'dataset')
}

function addFiles(event) {
  const files = Array.from(event.target.files)
  event.target.value = ''
  return addBatch(files, 'file')
}

async function startEvaluate() {
  if (!canRun.value) return
  starting.value = true
  resetResult()
  try {
    const data = await evaluateApi.run({
      sources: state.sources.map(({ kind, id, display_name }) => ({ kind, id, display_name: display_name.trim() })),
      metrics: state.metrics,
      threshold: Number(state.threshold)
    })
    state.job_id = data.job_id
    track(data.job_id, data.total_figures)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    starting.value = false
  }
}

async function cancelJob() {
  try {
    await ElMessageBox.confirm('确认取消评估？本轮结果将被丢弃，不可导出与保存。', '取消评估', {
      type: 'warning',
      confirmButtonText: '取消评估',
      cancelButtonText: '继续等待'
    })
    await cancel()
    resetResult()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(humanError(error))
  }
}

async function loadResult(jobId) {
  const data = await evaluateApi.getResult(jobId)
  selected.value = 0
  result.value = data
  state.result_ref = { job_id: jobId, kind: 'evaluate' }
  state.job_id = jobId
  const base = `evaluate-${shortId(jobId)}`
  if (!state.exportName) state.exportName = base
  if (!state.saveName) state.saveName = base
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
    } else if (value === 'failed' && job.value?.error_message) {
      ElMessage.error(job.value.error_message)
    } else if (value === 'cancelled') {
      resetResult()
    }
  }
)

function retryFigure(key) {
  delete figureFailed[key]
  figureVersion.value += 1
}

function historyFigureSrc(type) {
  if (!historyDetail.value?.evaluation_id) return ''
  return evaluateApi.historyFigureUrl(historyDetail.value.evaluation_id, type)
}

async function downloadFigure(type) {
  if (!state.result_ref?.job_id) return
  downloadingFigure.value = type
  try {
    const response = await evaluateApi.figureBlob(state.result_ref.job_id, type)
    saveBlob(response, `${type}.png`)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    downloadingFigure.value = ''
  }
}

async function exportAs(format) {
  if (!state.result_ref?.job_id) return
  const filename = state.exportName.trim()
  if (!filename) {
    ElMessage.error('文件名不能为空')
    return
  }
  exporting.value = true
  try {
    const response = await evaluateApi.exportResult(state.result_ref.job_id, { filename, format })
    saveBlob(response, `${filename}.${format === 'excel' ? 'xlsx' : 'csv'}`)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    exporting.value = false
  }
}

async function saveEvaluation() {
  if (!state.result_ref?.job_id) return
  const name = state.saveName.trim()
  if (!name) return
  saving.value = true
  try {
    const data = await evaluateApi.saveHistory(state.result_ref.job_id, name)
    state.savedEvaluationId = data.evaluation_id
    state.savedName = name
    ElMessage.success('评估已保存到历史')
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    saving.value = false
  }
}

function resetHistoryPage() {
  history.page = 1
  loadHistory()
}

async function loadHistory() {
  history.loading = true
  history.error = ''
  try {
    const data = await evaluateApi.listHistory({
      q: historyQuery.value.trim() || undefined,
      page: history.page,
      page_size: history.page_size
    })
    history.items = data.items || []
    history.total = data.total
    history.page = data.page
  } catch (error) {
    history.error = humanError(error)
  } finally {
    history.loading = false
  }
}

function openHistory(row) {
  historySelected.value = 0
  historyDetail.value = null
  historyDetailError.value = ''
  activeHistoryId.value = row.evaluation_id
  Object.keys(figureFailed)
    .filter((key) => key.startsWith('h-'))
    .forEach((key) => delete figureFailed[key])
  historyOpen.value = true
  historyLoading.value = true
  loadHistoryDetail(row.evaluation_id)
}

async function loadHistoryDetail(passedId) {
  const id = typeof passedId === 'string' ? passedId : activeHistoryId.value
  if (!id) {
    historyLoading.value = false
    return
  }
  activeHistoryId.value = id
  historyLoading.value = true
  historyDetailError.value = ''
  try {
    historyDetail.value = await evaluateApi.getHistory(id)
  } catch (error) {
    historyDetailError.value = humanError(error)
  } finally {
    historyLoading.value = false
  }
}

async function removeHistory(row) {
  try {
    await ElMessageBox.confirm(`确认删除评估「${row.name}」？删除后不可恢复。`, '删除评估', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  try {
    await evaluateApi.deleteHistory(row.evaluation_id)
    if (historyDetail.value?.evaluation_id === row.evaluation_id) historyOpen.value = false
    ElMessage.success('已删除')
    await loadHistory()
  } catch (error) {
    ElMessage.error(humanError(error))
  }
}

async function downloadHistoryFigure(type) {
  const id = historyDetail.value?.evaluation_id
  if (!id) return
  downloadingFigure.value = `h-${type}`
  try {
    const response = await evaluateApi.historyFigureBlob(id, type)
    saveBlob(response, `${type}.png`)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    downloadingFigure.value = ''
  }
}

async function exportHistoryAs(format) {
  const id = historyDetail.value?.evaluation_id
  if (!id) return
  const filename = historyDetail.value?.name || `evaluate-${shortId(id)}`
  exporting.value = true
  try {
    const response = await evaluateApi.exportHistory(id, { filename, format })
    saveBlob(response, `${filename}.${format === 'excel' ? 'xlsx' : 'csv'}`)
  } catch (error) {
    ElMessage.error(humanError(error))
  } finally {
    exporting.value = false
  }
}

async function confirmReset() {
  try {
    await ElMessageBox.confirm('重置会清空本页进度与未保存结果，已保存的历史评估不受影响。', '重置页面', {
      type: 'warning',
      confirmButtonText: '重置',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  resetJob()
  pending.value = []
  resetResult()
  await page.reset()
}

async function restore() {
  if (state.source && state.sourceInfo && !state.sources.length) {
    appendSource(state.source.kind, state.source.id, state.source.label, state.sourceInfo)
    state.source = null
    state.sourceInfo = null
  }
  normalizeMetrics()
  const jobId = state.result_ref?.job_id || state.job_id
  if (!jobId) return
  try {
    const data = await getJob(jobId)
    if (data.status === 'success') {
      job.value = data
      await loadResult(jobId)
    } else if (['queued', 'running'].includes(data.status)) {
      state.job_id = data.job_id
      adopt(data)
    } else {
      resetResult()
    }
  } catch (error) {
    resetResult()
  }
}

onMounted(async () => {
  await page.ready
  await loadDatasets()
  await restore()
  if (state.mode === 'history') loadHistory()
})
</script>

<style scoped>
.seg {
  display: inline-flex;
  gap: 2px;
  padding: 3px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 6px;
}

.seg-item {
  border: 0;
  background: transparent;
  color: var(--text-muted);
  font-weight: 400;
  font-size: 12.5px;
  height: 26px;
  padding: 0 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: 0.12s ease;
}

.seg-item.active {
  background: var(--surface-3);
  color: #ffffff;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.field-label {
  font-size: 12.5px;
  font-weight: 400;
  color: var(--text-muted);
}

.hint {
  font-size: 12px;
  color: var(--text-soft);
  line-height: 1.55;
}

.form-error {
  color: var(--danger);
  font-size: 12.5px;
  margin-top: 8px;
}

.option {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.recognized {
  margin-top: 14px;
  padding: 10px 12px;
  border-radius: 5px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 10px;
}

.metric-item {
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-2);
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
}

.metric-hint {
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--text-muted);
}

.threshold-hint {
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-soft);
}

.metric-item.off {
  opacity: 0.6;
}

.metric-item .soft {
  font-size: 12px;
}

.threshold-row {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.threshold-row :deep(.el-slider) {
  flex: 1;
  min-width: 180px;
}

.result-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.7fr) minmax(0, 1.3fr);
  gap: 16px;
}

.metric-table {
  align-self: start;
}

.figure-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
}

.figure-card {
  margin: 0;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-2);
  overflow: hidden;
}

.figure-card figcaption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 12px;
  border-bottom: 1px solid var(--border);
  font-size: 12.5px;
}

.figure-card img {
  display: block;
  width: 100%;
  height: auto;
  background: white;
}

.figure-hint {
  padding: 8px 12px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-muted);
}

.figure-failed {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 180px;
  color: var(--text-muted);
  font-size: 12.5px;
}

.export-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

.drawer {
  padding-bottom: 12px;
}

@media (max-width: 900px) {
  .result-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

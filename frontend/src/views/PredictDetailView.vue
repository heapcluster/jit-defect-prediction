<template>
  <div class="stack">
    <PageHeader title="预测详情" :subtitle="subtitle">
      <template #actions>
        <el-button @click="goBack">{{ isDataset ? '← 返回数据存储' : '← 返回预测结果' }}</el-button>
      </template>
    </PageHeader>

    <div v-if="loading" class="stack">
      <SectionCard index="01" title="预测信息">
        <el-skeleton :rows="3" animated />
      </SectionCard>
    </div>

    <SectionCard v-else-if="loadError" index="01" title="预测信息">
      <ErrorState :message="loadError" @retry="load" />
      <template #footer>
        <span class="muted">{{ isDataset ? '该数据集可能已被删除，返回数据存储可重新选择。' : '结果可能已失效，返回列表可重新发起预测。' }}</span>
        <el-button @click="goBack">{{ isDataset ? '返回数据存储' : '返回列表' }}</el-button>
      </template>
    </SectionCard>

    <template v-else-if="detail">
      <SectionCard index="01" title="预测信息" description="只读；真实标签仅在有标签数据时显示">
        <div class="meta-grid">
          <div><span>提交哈希</span><strong class="mono">{{ detail.commit_hash }}</strong></div>
          <div><span>提交说明</span><strong>{{ detail.commit_message || '—' }}</strong></div>
          <div><span>作者</span><strong>{{ detail.author_name || '—' }}</strong></div>
          <div><span>提交时间</span><strong>{{ formatTime(detail.author_date) }}</strong></div>
          <div v-if="detail.actual_label !== null && detail.actual_label !== undefined">
            <span>真实标签</span>
            <strong>{{ detail.actual_label === 1 ? '缺陷' : '正常' }}</strong>
          </div>
          <div><span>模型</span><strong class="mono">{{ detail.model || '—' }}</strong></div>
          <div><span>概率阈值</span><strong>{{ Number(detail.threshold).toFixed(2) }}</strong></div>
          <div><span>预测概率</span><strong>{{ Number(detail.risk_score).toFixed(4) }}</strong></div>
          <div>
            <span>预测结果</span>
            <strong>
              <span class="pill" :class="detail.predicted_label === 1 ? 'danger' : 'success'">
                {{ detail.predicted_label === 1 ? '缺陷' : '正常' }}
              </span>
            </strong>
          </div>
        </div>
      </SectionCard>

      <SectionCard index="02" title="预测结果解释" description="切换技术后按需计算，刷新页面不保留上次解释">
        <template #aside>
          <el-radio-group v-model="technique" size="small" :disabled="explainLoading" @change="loadExplain">
            <el-radio-button v-for="item in techniques" :key="item.value" :value="item.value">{{ item.label }}</el-radio-button>
          </el-radio-group>
        </template>

        <div v-if="line === 'semantic'" class="hint">语义向量模型不支持 SHAP，请使用 LIME 或置换重要性；贡献表展示前 10 个向量维度。</div>

        <div v-if="explainLoading" class="loading-block">
          <span class="spinner" /> 正在计算特征贡献…
        </div>
        <ErrorState v-else-if="explainError" :message="explainError" @retry="loadExplain" />

        <template v-else-if="explainItems.length">
          <div class="explain-grid" :class="{ single: line === 'semantic' }">
            <el-table :data="explainItems" size="small" class="explain-table">
              <el-table-column label="特征" width="180">
                <template #default="{ row }"><span class="mono">{{ row.feature }}</span></template>
              </el-table-column>
              <el-table-column label="贡献值" align="right" width="130">
                <template #default="{ row }">{{ Number(row.contribution).toFixed(5) }}</template>
              </el-table-column>
              <el-table-column label="方向" width="100" align="center">
                <template #default="{ row }">
                  <span class="pill" :class="row.direction === 'positive' ? 'danger' : 'success'">
                    {{ row.direction === 'positive' ? '正向' : '负向' }}
                  </span>
                </template>
              </el-table-column>
            </el-table>
            <div v-if="line === 'expert'" class="chart-panel">
              <EChart :option="barOption" height="340px" />
            </div>
          </div>
          <div v-if="explainNote" class="pill warning">{{ explainNote }}</div>
        </template>
        <div v-else class="muted">选择解释技术后展示特征贡献。</div>
      </SectionCard>

      <SectionCard index="03" title="缺陷定位与修复" description="基于本地仓库定位可疑改动。配置模型后优先使用 LLM，未配置或调用失败时使用本地规则。">
        <div v-if="localizeLoading" class="loading-block">
          <span class="spinner" /> 正在解析变更文件…
        </div>
        <div v-else-if="localizeNotice" class="notice">{{ localizeNotice }}</div>
        <ErrorState v-else-if="localizeError" :message="localizeError" @retry="loadLocalize" />
        <div v-else-if="!files.length" class="notice">该提交没有可展示的改动行。</div>

        <div v-else class="files">
          <article v-for="file in files" :key="file.path" class="file-card">
            <button type="button" class="file-head" :aria-expanded="expanded === file.path" @click="toggleFile(file.path)">
              <span class="mono file-path">{{ file.path }}</span>
              <span class="pill" :class="scoreClass(file.suspicious_score)">
                可疑度 {{ Number(file.suspicious_score).toFixed(2) }}
              </span>
              <span class="soft">{{ file.lines.length }} 行改动</span>
              <span class="chevron">{{ expanded === file.path ? '收起 diff' : '展开 diff' }}</span>
            </button>

            <div v-if="expanded === file.path" class="diff">
              <div
                v-for="line in file.lines"
                :key="`${file.path}-${line.no}-${line.type}`"
                class="diff-row"
                :class="[line.type, { suspicious: line.suspicious }]"
              >
                <span class="line-no">{{ line.no }}</span>
                <span class="line-mark">{{ line.type === 'added' ? '+' : line.type === 'removed' ? '−' : ' ' }}</span>
                <span class="line-code">{{ line.content || ' ' }}</span>
                <span v-if="line.suspicious" class="pill danger">可疑</span>
                <p v-if="line.suspicious && line.suggestion" class="suggestion">
                  <strong>修复建议 · {{ line.suggestion_source === 'llm' ? 'LLM' : '本地规则' }}</strong>
                  {{ line.suggestion }}
                </p>
              </div>
            </div>
          </article>
        </div>
      </SectionCard>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import ErrorState from '../components/ErrorState.vue'
import EChart from '../components/EChart.vue'
import * as predictApi from '../api/predict'
import * as datasetsApi from '../api/datasets'
import { humanError, formatTime } from '../utils/format'
import { CHART } from '../utils/chart'

const props = defineProps({
  mode: { type: String, default: 'job' }
})

const route = useRoute()
const router = useRouter()

const isDataset = props.mode === 'dataset'
const jobId = String(route.params.jobId || '')
const datasetId = String(route.params.datasetId || '')
const commitHash = String(route.params.commitHash || '')

const loading = ref(true)
const loadError = ref('')
const detail = ref(null)

const technique = ref('shap')
const explainLoading = ref(false)
const explainError = ref('')
const explainItems = ref([])
const explainNote = ref('')

const localizeLoading = ref(false)
const localizeError = ref('')
const localizeNotice = ref('')
const files = ref([])
const expanded = ref('')

const TECHNIQUE_LABEL = {
  shap: 'SHAP',
  lime: 'LIME',
  permutation: '置换重要性'
}

const line = computed(() => {
  if (detail.value?.line === 'semantic' || detail.value?.line === 'expert') return detail.value.line
  const model = detail.value?.model || ''
  return model.startsWith('semantic-') ? 'semantic' : 'expert'
})

const techniques = computed(() => {
  if (line.value === 'semantic') {
    return [
      { value: 'lime', label: TECHNIQUE_LABEL.lime },
      { value: 'permutation', label: TECHNIQUE_LABEL.permutation }
    ]
  }
  return [
    { value: 'shap', label: TECHNIQUE_LABEL.shap },
    { value: 'lime', label: TECHNIQUE_LABEL.lime },
    { value: 'permutation', label: TECHNIQUE_LABEL.permutation }
  ]
})

const subtitle = computed(() => {
  if (!detail.value) {
    return `${isDataset ? route.params.datasetId : route.params.jobId || '—'}，${route.params.commitHash || '—'}`
  }
  const model = detail.value.model || '外部模型'
  return `${model}，${String(detail.value.commit_hash).slice(0, 8)}`
})

const barOption = computed(() => {
  const items = [...explainItems.value].reverse()
  return {
    grid: { left: 104, right: 24, top: 18, bottom: 26 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: CHART.rule } },
      axisLine: { lineStyle: { color: CHART.ruleStrong } },
      axisLabel: { color: CHART.muted, fontSize: 12 }
    },
    yAxis: {
      type: 'category',
      data: items.map((item) => item.feature),
      axisLine: { lineStyle: { color: CHART.ruleStrong } },
      axisLabel: { color: CHART.muted, fontSize: 12 }
    },
    series: [
      {
        type: 'bar',
        data: items.map((item) => ({
          value: item.contribution,
          itemStyle: { color: item.contribution >= 0 ? CHART.red : CHART.green, borderRadius: [0, 3, 3, 0] }
        })),
        barMaxWidth: 16
      }
    ]
  }
})

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    detail.value = isDataset
      ? await datasetsApi.predictionDetail(datasetId, commitHash)
      : await predictApi.getDetail(jobId, commitHash)
    technique.value = line.value === 'semantic' ? 'lime' : 'shap'
    await loadExplain()
    await loadLocalize()
  } catch (error) {
    loadError.value = humanError(error)
  } finally {
    loading.value = false
  }
}

async function loadExplain() {
  if (!detail.value) return
  const value = technique.value
  if (line.value === 'semantic' && value === 'shap') {
    technique.value = 'lime'
    return
  }
  explainLoading.value = true
  explainError.value = ''
  explainItems.value = []
  explainNote.value = ''
  try {
    const data = isDataset
      ? await datasetsApi.predictionExplain(datasetId, commitHash, value)
      : await predictApi.explain({
          job_id: jobId,
          commit_hash: commitHash,
          technique: value
        })
    explainItems.value = data.items || []
    explainNote.value = data.note || ''
  } catch (error) {
    explainError.value = humanError(error)
  } finally {
    explainLoading.value = false
  }
}

async function loadLocalize() {
  localizeError.value = ''
  localizeNotice.value = ''
  files.value = []
  expanded.value = ''
  if (!detail.value?.repo_available) {
    localizeNotice.value = '该数据集来自外部导入，未关联仓库，不支持缺陷定位。'
    return
  }
  localizeLoading.value = true
  try {
    const data = isDataset
      ? await datasetsApi.predictionLocalize(datasetId, commitHash)
      : await predictApi.localize({ job_id: jobId, commit_hash: commitHash })
    files.value = data.files || []
    if (files.value.length) expanded.value = files.value[0].path
  } catch (error) {
    const reason = error?.detail?.reason
    if (reason === 'no_repo') {
      localizeNotice.value = '该数据集缺少仓库来源，不支持缺陷定位。'
    } else if (reason === 'commit_missing') {
      localizeNotice.value = '本地仓库缓存缺少该提交，无法展示源码定位。'
    } else {
      localizeError.value = humanError(error)
    }
  } finally {
    localizeLoading.value = false
  }
}

function toggleFile(path) {
  expanded.value = expanded.value === path ? '' : path
}

function scoreClass(score) {
  if (score >= 0.7) return 'danger'
  if (score >= 0.4) return 'warning'
  return 'success'
}

function goBack() {
  router.push(isDataset ? '/storage' : '/predict')
}

onMounted(load)
</script>

<style scoped>
.meta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px 24px;
}

.meta-grid > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.meta-grid span {
  font-size: 12px;
  color: var(--text-muted);
}

.meta-grid strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  word-break: break-all;
}

.hint {
  font-size: 12.5px;
  color: var(--text-soft);
  margin-bottom: 12px;
}

.loading-block {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-muted);
  font-size: 12.5px;
  padding: 18px 0;
}

.spinner {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid var(--border-strong);
  border-top-color: var(--primary);
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.explain-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 16px;
}

.explain-grid.single {
  grid-template-columns: minmax(0, 1fr);
}

.chart-panel {
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-2);
  padding: 10px;
}

.notice {
  padding: 14px 16px;
  border: 1px dashed var(--border-strong);
  border-radius: 6px;
  background: #1b1b1b;
  color: var(--text-muted);
  font-size: 12.5px;
}

.files {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.file-card {
  border: 1px solid var(--border);
  border-radius: 6px;
  overflow: hidden;
}

.file-head {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 14px;
  background: var(--surface-2);
  border: 0;
  cursor: pointer;
  text-align: left;
  font: inherit;
}

.file-head:hover {
  background: var(--surface-3);
}

.file-path {
  font-weight: 600;
  color: var(--text);
}

.chevron {
  margin-left: auto;
  font-size: 12px;
  color: var(--primary-text);
}

.diff {
  padding: 8px 0;
  overflow-x: auto;
  background: #141414;
}

.diff-row {
  display: grid;
  grid-template-columns: 54px 20px minmax(0, 1fr) auto;
  align-items: start;
  gap: 6px;
  padding: 3px 14px;
  font-family: var(--mono);
  font-size: 12px;
  color: var(--text);
  white-space: pre;
}

.diff-row.added {
  background: rgba(137, 209, 133, 0.08);
}

.diff-row.removed {
  background: rgba(244, 135, 113, 0.1);
}

.diff-row.suspicious {
  box-shadow: inset 3px 0 0 var(--warning);
}

.line-no {
  color: #6f6f6f;
  text-align: right;
  user-select: none;
}

.line-mark {
  color: var(--text-muted);
  user-select: none;
}

.line-code {
  white-space: pre-wrap;
  word-break: break-word;
}

.diff-row .pill {
  font-size: 12px;
}

.suggestion strong { margin-right: 8px; }

.suggestion {
  grid-column: 2 / -1;
  margin: 4px 0 6px;
  padding: 6px 10px;
  border-radius: 5px;
  background: var(--warning-soft);
  color: var(--warning);
  font-family: var(--font);
  font-size: 12px;
  white-space: normal;
}

@media (max-width: 900px) {
  .explain-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

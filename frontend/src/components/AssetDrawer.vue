<template>
  <el-drawer
    :model-value="modelValue"
    :title="asset?.name || '资产详情'"
    size="560px"
    destroy-on-close
    @update:model-value="$emit('update:modelValue', $event)"
    @open="load"
  >
    <div v-if="asset" class="drawer">
      <div class="kv-row">
        <span class="kv"><em>类型</em><b>{{ asset.type === 'dataset' ? '数据集' : '模型' }}</b></span>
        <span class="kv"><em>{{ asset.type === 'dataset' ? '来源' : '模型线' }}</em><b>{{ badgeLabel }}</b></span>
        <span class="kv"><em>状态</em><b :class="statusTone">{{ STATUS[asset.status] || asset.status }}</b></span>
      </div>

      <div v-if="asset.type === 'dataset'" class="stack">
        <div class="meta-grid">
          <div><span>模型线</span><strong>{{ LINE[detail?.line] || '—' }}</strong></div>
          <div><span>样本</span><strong>{{ detail?.sample_count ?? asset.sample_count ?? '—' }}</strong></div>
          <div><span>正 / 负</span><strong>{{ detail?.pos_count ?? '—' }} / {{ detail?.neg_count ?? '—' }}</strong></div>
          <div><span>仓库</span><strong class="mono">{{ detail?.repo_url || '—' }}</strong></div>
          <div><span>分支</span><strong>{{ detail?.branch || '—' }}</strong></div>
          <div><span>生成时间</span><strong>{{ formatTime(asset.created_at) }}</strong></div>
        </div>

        <div class="row-between">
          <strong>成员</strong>
          <div class="row">
            <span v-if="canOpenResult" class="soft">点击任意一行查看该提交的预测详情</span>
            <el-button size="small" @click="$emit('download', asset)">下载</el-button>
          </div>
        </div>

        <el-table
          v-loading="loading"
          :data="detail?.members?.items || []"
          size="small"
          height="360"
          border
          :class="{ clickable: canOpenResult }"
          @row-click="onRowClick"
        >
          <el-table-column type="index" label="序号" width="72" :index="rowIndex" />
          <el-table-column
            v-for="column in displayColumns"
            :key="column"
            :prop="column"
            :label="columnLabel(column)"
            min-width="130"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <span v-if="isLabelColumn(column) && hasValue(row[column])" class="pill" :class="isPositive(row[column]) ? 'danger' : 'success'">
                {{ formatCell(row[column], column) }}
              </span>
              <span v-else :class="{ mono: column === 'commit_hash', soft: isLabelColumn(column) }">
                {{ formatCell(row[column], column) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
        <div class="row-between">
          <span class="soft">{{ columnNote }}</span>
          <el-pagination
            v-if="(detail?.members?.total || 0) > pageSize"
            v-model:current-page="page"
            :page-size="pageSize"
            :total="detail?.members?.total || 0"
            layout="prev, pager, next"
            small
            @current-change="loadMembers"
          />
        </div>
      </div>

      <div v-else class="stack">
        <div class="meta-grid">
          <div><span>模型线</span><strong>{{ LINE[asset.badge] || asset.badge || '—' }}</strong></div>
          <div><span>算法</span><strong class="mono">{{ asset.algo || '—' }}</strong></div>
          <div><span>框架</span><strong>{{ asset.framework || '—' }}</strong></div>
          <div><span>格式</span><strong>{{ asset.format ? `.${asset.format}` : '—' }}</strong></div>
          <div><span>文件大小</span><strong>{{ sizeText }}</strong></div>
          <div><span>生成时间</span><strong>{{ formatTime(asset.created_at) }}</strong></div>
        </div>

        <strong>指标</strong>
        <el-table :data="metricRows" size="small" border>
          <el-table-column prop="name" label="指标" width="120" />
          <el-table-column label="训练" align="right">
            <template #default="{ row }">{{ formatPercent(row.train) }}</template>
          </el-table-column>
          <el-table-column label="验证" align="right">
            <template #default="{ row }">{{ formatPercent(row.valid) }}</template>
          </el-table-column>
        </el-table>

        <div class="row">
          <el-button type="primary" @click="$emit('download', asset)">下载模型文件</el-button>
        </div>
      </div>
    </div>
  </el-drawer>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getDataset } from '../api/datasets'
import { formatPercent, formatTime, columnLabel, formatCell, isLabelColumn, LINE, STATUS, statusType } from '../utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  asset: { type: Object, default: null }
})

defineEmits(['update:modelValue', 'download'])

const router = useRouter()
const detail = ref(null)
const loading = ref(false)
const page = ref(1)
const pageSize = 20

const badgeLabel = computed(() => {
  if (!props.asset) return '—'
  if (props.asset.type === 'dataset') return SOURCE_LABEL[props.asset.badge] || props.asset.badge || '—'
  return LINE[props.asset.badge] || props.asset.badge || '—'
})

const statusTone = computed(() => {
  const tone = statusType(props.asset?.status)
  if (tone === 'success' || tone === 'danger' || tone === 'warning') return tone
  return ''
})

const SOURCE_LABEL = {
  git_repo: '原始',
  upload: '导入清洗',
  clean: '清洗',
  split: '测试集',
  prediction: '预测结果'
}

const CORE = ['commit_hash', 'author_date', 'author_name', 'contains_bug']
const MAX_COLUMNS = 40

const displayColumns = computed(() => {
  const columns = detail.value?.columns || []
  if (columns.length <= MAX_COLUMNS) return columns
  const core = columns.filter((column) => CORE.includes(column))
  const rest = columns.filter((column) => !CORE.includes(column))
  return [...core, ...rest.slice(0, MAX_COLUMNS - core.length)]
})

const columnNote = computed(() => {
  const total = (detail.value?.columns || []).length
  if (!total) return '暂无列信息'
  if (total <= displayColumns.value.length) return `共 ${total} 列，已全部展示`
  return `共 ${total} 列，此处展示前 ${displayColumns.value.length} 列，完整数据请下载`
})

const canOpenResult = computed(() => props.asset?.badge === 'prediction' && Boolean(props.asset?.id))

const metricRows = computed(() => {
  const metrics = props.asset?.metrics || {}
  const train = metrics.train || {}
  const valid = metrics.valid || {}
  return ['accuracy', 'precision', 'recall', 'f1', 'auc', 'mcc'].map((name) => ({
    name: name.toUpperCase(),
    train: train[name],
    valid: valid[name]
  }))
})

const sizeText = computed(() => {
  const size = props.asset?.size_bytes
  if (!size) return '—'
  if (size > 1024 * 1024) return `${(size / 1024 / 1024).toFixed(2)} MB`
  return `${(size / 1024).toFixed(1)} KB`
})

function hasValue(value) {
  return value !== null && value !== undefined && value !== ''
}

function isPositive(value) {
  return value === true || value === 1 || value === '1' || value === 'True'
}

function rowIndex(index) {
  return (page.value - 1) * pageSize + index + 1
}

function onRowClick(row) {
  if (!canOpenResult.value || !row?.commit_hash) return
  router.push(`/storage/datasets/${props.asset.id}/commit/${row.commit_hash}`)
}

async function loadMembers() {
  if (!props.asset || props.asset.type !== 'dataset') return
  loading.value = true
  try {
    detail.value = await getDataset(props.asset.id, { page: page.value, page_size: pageSize })
  } finally {
    loading.value = false
  }
}

function load() {
  detail.value = null
  page.value = 1
  if (props.asset?.type === 'dataset') loadMembers()
}
</script>

<style scoped>
.drawer {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 20px;
}

.meta-grid > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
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

.clickable :deep(.el-table__row) {
  cursor: pointer;
}
</style>

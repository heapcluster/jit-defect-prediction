export const SOURCE_TYPE = {
  git_repo: '原始',
  upload: '导入清洗',
  clean: '清洗',
  split: '测试集',
  prediction: '预测结果'
}

export const LINE = {
  expert: '专家特征',
  semantic: '语义向量'
}

export const STATUS = {
  ready: '可用',
  failed: '异常',
  available: '可用',
  missing: '文件缺失'
}

export const JOB_STATUS = {
  queued: '排队中',
  running: '运行中',
  success: '成功',
  failed: '失败',
  cancelled: '已取消'
}

export const METRIC_LABEL = {
  accuracy: 'Accuracy',
  precision: 'Precision',
  recall: 'Recall',
  f1: 'F1',
  auc: 'AUC',
  ap: 'AP',
  mcc: 'MCC'
}

export const FIGURE_LABEL = {
  roc: 'ROC 曲线',
  pr: 'PR 曲线',
  confusion: '混淆矩阵',
  bar: '指标柱状图',
  threshold: '阈值变化曲线',
  distribution: '预测概率分布图',
  calibration: '概率校准图'
}

export const COLUMN_LABELS = {
  commit_hash: '提交哈希',
  commit_message: '提交说明',
  author_date: '提交时间',
  author_name: '作者',
  author_email: '作者邮箱',
  author_date_unix_timestamp: '提交时间戳',
  contains_bug: '真实标签',
  risk_score: '预测概率',
  predicted_label: '预测结果',
  actual_label: '真实标签',
  threshold: '概率阈值',
  fix: '是否修复提交',
  ns: '修改子系统数',
  nd: '修改目录数',
  nf: '修改文件数',
  entrophy: '修改分布熵',
  la: '新增行数',
  ld: '删除行数',
  lt: '修改前文件行数',
  ndev: '历史开发者数',
  age: '文件平均年龄(天)',
  nuc: '历史修改次数',
  exp: '开发者经验',
  rexp: '近期开发者经验',
  sexp: '子系统开发者经验'
}

export function columnLabel(column) {
  return COLUMN_LABELS[column] || column
}

const LABEL_COLUMNS = ['contains_bug', 'predicted_label', 'actual_label']

export function isLabelColumn(column) {
  return LABEL_COLUMNS.includes(column)
}

export function formatCell(value, column) {
  if (value === null || value === undefined || value === '') return '—'
  if (LABEL_COLUMNS.includes(column)) {
    return value === true || value === 1 || value === '1' || value === 'True' ? '缺陷' : '正常'
  }
  if (column === 'risk_score' || column === 'threshold') return Number(value).toFixed(4)
  if (typeof value === 'number') return Number(value.toFixed(4))
  return String(value)
}

export function statusType(status) {
  if (status === 'available' || status === 'ready' || status === 'success') return 'success'
  if (status === 'failed' || status === 'missing') return 'danger'
  if (status === 'running') return 'warning'
  return 'info'
}

export function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

export function formatPercent(value, digits = 2) {
  if (value === null || value === undefined || value === '') return '—'
  const number = Number(value)
  if (Number.isNaN(number)) return '—'
  return `${(number * 100).toFixed(digits)}%`
}

export function formatNumber(value, digits = 4) {
  if (value === null || value === undefined || value === '') return '—'
  const number = Number(value)
  if (Number.isNaN(number)) return '—'
  return String(Number(number.toFixed(digits)))
}

export function maskHash(hash, head = 8) {
  if (!hash) return '—'
  return hash.length > head + 4 ? `${hash.slice(0, head)}…` : hash
}

export function jobName(label, jobId, kind = '') {
  const base = String(label || '').replace(/\.(csv|xlsx)$/i, '').replace(/[^A-Za-z0-9一-鿿_-]+/g, '-') || 'data'
  const suffix = `${kind ? '-' + kind : ''}-${shortId(jobId)}`
  return base.slice(0, 128 - suffix.length) + suffix
}

export function shortId(value) {
  if (!value) return '—'
  return String(value).replace(/^[a-z]+_/, '').slice(0, 8)
}

export function errorDetailText(error) {
  const detail = error?.detail
  if (!detail) return ''
  if (detail.mismatch) {
    const item = detail.mismatch
    return `第 ${item.column_index} 列期望 ${item.expected ?? '—'}，实际 ${item.actual ?? '无'}`
  }
  if (Array.isArray(detail.invalid_rows) && detail.invalid_rows.length) {
    return `非法行号：${detail.invalid_rows.join('、')}`
  }
  if (detail.duplicate_commit_hash) {
    return `重复提交：${detail.duplicate_commit_hash}`
  }
  return ''
}

export function humanError(error) {
  const extra = errorDetailText(error)
  if (!extra) return error?.message || '请求失败'
  return `${error.message}（${extra}）`
}


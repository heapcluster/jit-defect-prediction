<template>
  <div v-if="job" class="job-panel">
    <div class="job-top">
      <div class="row">
        <span class="dot" :class="statusClass" />
        <strong>{{ statusText }}</strong>
        <span v-if="job.current_stage" class="stage">{{ job.current_stage }}</span>
      </div>
      <div class="row">
        <span class="mono soft">{{ job.job_id }}</span>
        <span class="mono soft">{{ elapsed }}s</span>
        <el-button v-if="isRunning" size="small" @click="$emit('cancel')">取消</el-button>
      </div>
    </div>
    <el-progress
      :percentage="progress"
      :status="isFailed ? 'exception' : isSuccess ? 'success' : undefined"
      :stroke-width="6"
      :show-text="false"
    />
    <div class="job-meta">
      <span>进度 {{ job.done }} / {{ job.total || '—' }}</span>
      <span v-if="job.error_message" class="error">{{ job.error_message }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { JOB_STATUS } from '../utils/format'

const props = defineProps({
  job: { type: Object, default: null },
  elapsed: { type: Number, default: 0 },
  progress: { type: Number, default: 0 },
  isRunning: { type: Boolean, default: false },
  isSuccess: { type: Boolean, default: false },
  isFailed: { type: Boolean, default: false }
})

defineEmits(['cancel'])

const statusText = computed(() => JOB_STATUS[props.job?.status] || props.job?.status || '')
const statusClass = computed(() => ({
  running: props.isRunning,
  success: props.isSuccess,
  failed: props.isFailed
}))
</script>

<style scoped>
.job-panel {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 12px 14px;
  border-radius: 6px;
  background: var(--surface-2);
  border: 1px solid var(--rule);
}

.job-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.job-top strong {
  font-size: 13px;
  font-weight: 600;
}

.stage {
  color: var(--text-muted);
  font-size: 12.5px;
}

.dot {
  width: 6px;
  height: 6px;
  flex: 0 0 6px;
  border-radius: 50%;
  background: var(--text-soft);
}

.dot.running {
  background: var(--warning);
}

.dot.success {
  background: var(--success);
}

.dot.failed {
  background: var(--danger);
}

.job-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  color: var(--text-muted);
  flex-wrap: wrap;
  font-variant-numeric: tabular-nums;
}

.error {
  color: var(--danger);
}
</style>

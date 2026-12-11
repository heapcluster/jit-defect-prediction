<template>
  <div class="error-state">
    <div class="body">
      <strong>{{ title }}</strong>
      <p>{{ message }}</p>
    </div>
    <el-button v-if="retry" size="small" @click="$emit('retry')">{{ retryLabel }}</el-button>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '操作未完成' },
  message: { type: String, default: '请稍后重试' },
  retry: { type: Boolean, default: true },
  retryLabel: { type: String, default: '重试' }
})

defineEmits(['retry'])
</script>

<style scoped>
.error-state {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 11px 14px;
  border-radius: 6px;
  background: var(--danger-soft);
  border: 1px solid rgba(244, 135, 113, 0.3);
  flex-wrap: wrap;
}

strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--danger);
}

p {
  margin-top: 2px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--text-muted);
}
</style>

<template>
  <div class="stats">
    <div v-for="item in items" :key="item.label" class="stat">
      <div class="stat-label">{{ item.label }}</div>
      <div class="stat-value" :class="item.tone">
        {{ item.value ?? '—' }}
        <span v-if="item.unit" class="unit">{{ item.unit }}</span>
      </div>
      <div v-if="item.hint" class="stat-hint">{{ item.hint }}</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  items: { type: Array, default: () => [] }
})
</script>

<style scoped>
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
}

.stat {
  padding: 12px 14px;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--radius);
}

.stat-label {
  font-size: 12px;
  font-weight: 400;
  color: var(--text-muted);
}

.stat-value {
  margin-top: 4px;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.stat-value.primary,
.stat-value.accent {
  color: var(--primary-text);
}

.stat-value.danger {
  color: var(--danger);
}

.unit {
  margin-left: 3px;
  font-size: 12px;
  font-weight: 400;
  color: var(--text-soft);
}

.stat-hint {
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-soft);
}
</style>

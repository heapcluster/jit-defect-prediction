<template>
  <div class="empty">
    <h3>{{ title }}</h3>
    <p v-if="description">{{ description }}</p>
    <div v-if="$slots.action" class="action">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '暂无数据' },
  description: { type: String, default: '' }
})
</script>

<style scoped>
.empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 26px 18px;
  text-align: left;
  border: 1px dashed var(--border-strong);
  border-radius: 6px;
  background: #1b1b1b;
}

h3 {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}

p {
  color: var(--text-muted);
  font-size: 12.5px;
  max-width: 560px;
  line-height: 1.6;
}

.action {
  margin-top: 6px;
}
</style>

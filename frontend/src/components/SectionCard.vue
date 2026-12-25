<template>
  <section class="section-card" :class="{ disabled }">
    <header class="card-head">
      <div class="head-main">
        <div>
          <h2>
            <span v-if="index" class="step-num">{{ index }}</span>
            {{ title }}
          </h2>
          <p v-if="description" class="desc">{{ description }}</p>
        </div>
      </div>
      <div class="head-aside">
        <slot name="aside" />
      </div>
    </header>
    <div class="card-body">
      <slot />
    </div>
    <footer v-if="$slots.footer" class="card-foot">
      <slot name="footer" />
    </footer>
  </section>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  index: { type: String, default: '' },
  disabled: { type: Boolean, default: false }
})
</script>

<style scoped>
.section-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  overflow: hidden;
}

.section-card.disabled {
  opacity: 0.55;
}

.card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 13px 18px;
  border-bottom: 1px solid var(--rule);
}

.head-main {
  min-width: 0;
}

h2 {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--text);
}

h2 .step-num {
  margin-right: 6px;
}

.desc {
  margin-top: 3px;
  color: var(--text-muted);
  font-size: 12.5px;
  line-height: 1.5;
}

.head-aside {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.card-body {
  padding: 18px;
}

.card-foot {
  padding: 11px 18px;
  border-top: 1px solid var(--rule);
  background: #1b1b1b;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .card-head {
    flex-direction: column;
    gap: 10px;
  }

  .head-aside {
    justify-content: flex-start;
  }
}
</style>

<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">J</div>
        <div class="brand-title">JIT 缺陷预测</div>
      </div>

      <nav class="nav" aria-label="主导航">
        <router-link
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item.to) }"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-foot">
        <span class="status-dot" aria-hidden="true" />
        <div class="grow env">
          <div class="env-name">{{ session.user?.display_name || '未登录' }}</div>
          <div v-if="account" class="env-id">{{ account }}</div>
        </div>
        <el-tooltip content="登出" placement="top">
          <button type="button" class="logout" aria-label="登出" @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
          </button>
        </el-tooltip>
      </div>
    </aside>

    <main class="main">
      <div class="content">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Coin,
  Cpu,
  DataLine,
  Download,
  Filter,
  Histogram,
  SwitchButton
} from '@element-plus/icons-vue'
import { clearSession, session, signOut } from '../stores/session'

const route = useRoute()
const router = useRouter()

const nav = [
  { to: '/storage', label: '数据存储', icon: Coin },
  { to: '/collect', label: '数据收集', icon: Download },
  { to: '/clean', label: '数据清洗', icon: Filter },
  { to: '/train', label: '模型训练', icon: Cpu },
  { to: '/predict', label: '模型预测', icon: DataLine },
  { to: '/evaluate', label: '模型评估', icon: Histogram }
]

function isActive(path) {
  return route.path === path || route.path.startsWith(`${path}/`)
}

const account = computed(() => {
  const user = session.user
  if (!user?.username) return ''
  return user.username === user.display_name ? '' : user.username
})

async function handleLogout() {
  await signOut()
  clearSession()
  router.replace('/login')
}
</script>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr);
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 14px 12px;
  background: var(--sidebar-bg);
  color: var(--text);
  border-right: 1px solid var(--rule);
  overflow: hidden;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 6px 14px;
  border-bottom: 1px solid var(--sidebar-line);
}

.brand-mark {
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  background: var(--primary);
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
}

.brand-title {
  color: #ffffff;
  font-size: 13.5px;
  font-weight: 600;
  letter-spacing: 0.01em;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: 12px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 36px;
  padding: 0 10px;
  border-radius: 5px;
  border-left: 2px solid transparent;
  color: var(--text);
  font-size: 13px;
  font-weight: 400;
  transition: background 0.12s ease, color 0.12s ease;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #ffffff;
}

.nav-item.active {
  background: var(--sidebar-active);
  border-left-color: var(--primary);
  color: #ffffff;
  font-weight: 500;
}

.nav-icon {
  font-size: 16px;
  color: var(--text-muted);
}

.nav-item.active .nav-icon,
.nav-item:hover .nav-icon {
  color: #ffffff;
}

.sidebar-foot {
  margin-top: auto;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 10px;
  border: 1px solid var(--rule);
  border-radius: 8px;
  background: var(--surface);
}

.status-dot {
  width: 6px;
  height: 6px;
  flex: 0 0 6px;
  border-radius: 50%;
  background: var(--success);
}

.env-name {
  color: var(--text);
  font-size: 12px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.env-id {
  margin-top: 2px;
  color: var(--text-soft);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout {
  flex: 0 0 26px;
  width: 26px;
  height: 26px;
  display: grid;
  place-items: center;
  border: 1px solid transparent;
  border-radius: 5px;
  background: transparent;
  color: var(--text-soft);
  cursor: pointer;
  transition: 0.12s ease;
}

.logout:hover {
  background: var(--surface-3);
  color: var(--text);
}

.main {
  min-width: 0;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.content {
  width: 100%;
  max-width: 1320px;
  margin: 0 auto;
  padding: 22px 24px 48px;
}

@media (max-width: 900px) {
  .shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar {
    position: static;
    height: auto;
    padding: 12px 14px;
    flex-direction: row;
    align-items: center;
    flex-wrap: wrap;
  }

  .brand {
    border-bottom: 0;
    padding: 0 12px 0 0;
  }

  .nav {
    flex-direction: row;
    overflow-x: auto;
    margin: 0;
    flex: 1;
    gap: 2px;
  }

  .nav-item {
    white-space: nowrap;
    padding: 0 10px;
    border-left: 0;
    border-bottom: 2px solid transparent;
  }

  .nav-item.active {
    border-bottom-color: var(--primary);
  }

  .sidebar-foot {
    display: none;
  }

  .content {
    padding: 18px 16px 40px;
  }
}
</style>

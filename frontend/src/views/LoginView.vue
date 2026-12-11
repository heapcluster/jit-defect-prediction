<template>
  <div class="login-page">
    <div class="login-grid">
      <section class="intro">
        <div class="brand">
          <div class="brand-mark">J</div>
          <span>JIT 缺陷预测</span>
        </div>
        <h1>在提交发生前，<br />看见缺陷风险。</h1>
        <p class="lead">
          从仓库收集、数据清洗，到模型训练、预测与评估，一条完整的即时缺陷预测工作流。
        </p>
        <div class="feature-list">
          <div class="feature"><span class="step-num">01</span> 状态流转可追踪</div>
          <div class="feature"><span class="step-num">02</span> 专家与语义双模型线</div>
          <div class="feature"><span class="step-num">03</span> 解释与缺陷定位</div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2>登录</h2>
          <p>使用课程演示账号进入系统</p>
        </div>
        <el-form @submit.prevent="submit">
          <el-form-item label="用户名">
            <el-input
              ref="usernameRef"
              v-model="username"
              placeholder="请输入用户名"
              autocomplete="username"
              :disabled="loading"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="password"
              type="password"
              show-password
              placeholder="请输入密码"
              autocomplete="current-password"
              :disabled="loading"
              @keyup.enter="submit"
            />
          </el-form-item>
          <div v-if="error" class="error" role="alert">{{ error }}</div>
          <el-button
            class="submit"
            type="primary"
            native-type="submit"
            :loading="loading"
            :disabled="!canSubmit"
          >
            登录
          </el-button>
        </el-form>
        <p class="footnote">账号由管理员通过命令行创建，不提供注册与找回密码。</p>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { humanError } from '../utils/format'
import { signIn } from '../stores/session'

const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const usernameRef = ref(null)

const canSubmit = computed(() => username.value.trim() && password.value && !loading.value)

onMounted(() => nextTick(() => usernameRef.value?.focus()))

async function submit() {
  if (!canSubmit.value) return
  loading.value = true
  error.value = ''
  try {
    await signIn(username.value.trim(), password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/storage'
    await router.replace(redirect)
  } catch (requestError) {
    error.value = requestError.status === 0 ? '无法连接服务器，请重试' : humanError(requestError)
    password.value = ''
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 40px 24px;
  background: var(--bg);
}

.login-grid {
  width: min(920px, 100%);
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 48px;
  align-items: center;
}

.intro {
  color: var(--text);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
  font-size: 14px;
  color: #ffffff;
  margin-bottom: 26px;
}

.brand-mark {
  width: 30px;
  height: 30px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  font-weight: 600;
  font-size: 14px;
  color: #ffffff;
  background: var(--primary);
}

.intro h1 {
  font-size: 32px;
  line-height: 1.28;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: #ffffff;
}

.lead {
  margin-top: 14px;
  color: var(--text-muted);
  font-size: 13.5px;
  line-height: 1.75;
  max-width: 420px;
}

.feature-list {
  margin-top: 26px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.feature {
  display: flex;
  align-items: baseline;
  gap: 10px;
  color: var(--text);
  font-size: 13px;
}

.card {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  padding: 26px 24px 20px;
}

.card-head h2 {
  font-size: 18px;
  font-weight: 600;
  color: var(--text);
}

.card-head p {
  margin-top: 4px;
  color: var(--text-muted);
  font-size: 12.5px;
  margin-bottom: 18px;
}

.error {
  margin-bottom: 12px;
  padding: 8px 10px;
  border-radius: 5px;
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 12.5px;
}

.submit {
  width: 100%;
  margin-top: 4px;
  height: 36px;
  font-size: 13.5px;
}

.footnote {
  margin-top: 16px;
  font-size: 12px;
  color: var(--text-soft);
  line-height: 1.6;
  text-align: center;
}

@media (max-width: 900px) {
  .login-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 28px;
  }

  .intro h1 {
    font-size: 26px;
  }

  .feature-list {
    display: none;
  }
}

@media (max-width: 768px) {
  .login-page {
    padding: 22px 16px;
  }

  .card {
    padding: 22px 18px 18px;
  }
}
</style>

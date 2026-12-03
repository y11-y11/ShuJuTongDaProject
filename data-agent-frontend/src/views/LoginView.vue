<template>
  <div class="login">
    <div class="login__brand">
      <div class="brand-inner">
        <div class="brand-logo">数据通达</div>
        <h1 class="brand-title">用自然语言，秒级获取你的数据答案</h1>
        <p class="brand-desc">面向企业内部数仓的 Text-to-SQL 智能数据问答 Agent。</p>
        <ul class="brand-points">
          <li>混合检索 + 编排校验，结果可信任</li>
          <li>多轮对话 + 指代消解，探索式分析</li>
          <li>表字段级权限治理，数据可管控</li>
        </ul>
      </div>
    </div>

    <div class="login__form">
      <el-card class="form-card" shadow="never">
        <h2 class="form-title">欢迎回来</h2>
        <p class="form-sub">请登录你的账号</p>
        <el-form @submit.prevent="submit">
          <el-form-item>
            <el-input v-model="username" size="large" placeholder="用户名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item>
            <el-input v-model="password" size="large" type="password" placeholder="密码" show-password :prefix-icon="Lock" @keyup.enter="submit" />
          </el-form-item>
          <el-button class="form-submit" type="primary" size="large" :loading="loading" @click="submit">
            登录
          </el-button>
        </el-form>
        <el-alert v-if="error" class="form-error" :title="error" type="error" :closable="false" show-icon />
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { login } from '@/api'

const router = useRouter()
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function submit() {
  if (!username.value || !password.value) {
    error.value = '请输入用户名和密码'
    return
  }
  loading.value = true
  error.value = ''
  try {
    await login(username.value, password.value)
    ElMessage.success('登录成功')
    router.push('/chat')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login {
  display: flex;
  height: 100%;
}
.login__brand {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--da-primary) 0%, var(--da-primary-active) 100%);
  color: #fff;
}
.brand-inner {
  max-width: 420px;
  padding: var(--da-space-xl);
}
.brand-logo {
  font-size: var(--da-font-lg);
  font-weight: 600;
  opacity: 0.9;
}
.brand-title {
  font-size: var(--da-font-3xl);
  line-height: 1.4;
  margin: var(--da-space-lg) 0 var(--da-space);
}
.brand-desc {
  font-size: var(--da-font-base);
  opacity: 0.85;
  margin-bottom: var(--da-space-lg);
}
.brand-points {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: var(--da-space-sm);
}
.brand-points li::before {
  content: '✓ ';
  font-weight: 600;
}
.login__form {
  width: 440px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--da-space-xl);
  background: var(--da-surface);
}
.form-card {
  width: 100%;
  border: none;
}
.form-title {
  margin: 0 0 var(--da-space-xs);
  font-size: var(--da-font-xl);
}
.form-sub {
  margin: 0 0 var(--da-space-lg);
  color: var(--da-text-muted);
  font-size: var(--da-font-sm);
}
.form-submit {
  width: 100%;
}
.form-error {
  margin-top: var(--da-space);
}
</style>

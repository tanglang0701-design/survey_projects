<script setup lang="ts">
import { onMounted, ref } from 'vue'

import http from '@/api/http'

const AGENT_URL = import.meta.env.VITE_AGENT_URL || 'http://127.0.0.1:5174'
const error = ref('')

onMounted(async () => {
  try {
    const response = await http.post<{ code: string }>('/auth/agent-code')
    const target = `${AGENT_URL.replace(/\/$/, '')}/sso?code=${encodeURIComponent(
      response.data.code,
    )}`
    window.location.replace(target)
  } catch (err: any) {
    error.value = err?.message || '进入 AI 助手失败'
  }
})
</script>

<template>
  <div class="agent-entry">
    <div class="agent-entry-card">
      <template v-if="error">
        <h2>无法进入 AI 助手</h2>
        <p>{{ error }}</p>
        <el-button type="primary" @click="$router.push('/surveys')">
          返回我的问卷
        </el-button>
      </template>
      <template v-else>
        <img
          class="agent-entry-big-mascot"
          src="/agent-mascot.svg"
          alt="SurveyStar AI 助手"
        />
        <div class="agent-entry-spinner" />
        <p>正在进入 AI 助手…</p>
      </template>
    </div>
  </div>
</template>

<style scoped>
.agent-entry {
  min-height: calc(100vh - 64px);
  display: grid;
  place-items: center;
  background: #f6f7f9;
}

.agent-entry-card {
  width: min(420px, calc(100% - 32px));
  padding: 30px;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  background: #fff;
  text-align: center;
}

.agent-entry-card h2 {
  margin: 0 0 8px;
}

.agent-entry-card p {
  color: #6b7280;
  line-height: 1.7;
}

.agent-entry-big-mascot {
  width: 88px;
  height: 88px;
  margin: 0 auto 14px;
  display: block;
  animation: mascot-float 2.4s ease-in-out infinite;
}

@keyframes mascot-float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-6px);
  }
}

.agent-entry-spinner {
  width: 28px;
  height: 28px;
  margin: 0 auto 14px;
  border: 3px solid #dbeafe;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { publicApi } from '@/api/public'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

// 不在代码中预填账号密码，避免开发账号随仓库泄露。
const username = ref('')
const password = ref('')
const loading = ref(false)
const allowRegistration = ref(true)

onMounted(async () => {
  try {
    const response = await publicApi.config()
    allowRegistration.value = response.data.allow_registration
  } catch {
    allowRegistration.value = true
  }
})

async function submit() {
  if (!username.value.trim() || !password.value) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await auth.login({
      username: username.value.trim(),
      password: password.value,
    })
    ElMessage.success('登录成功')
    const redirect = route.query.redirect
    router.push(typeof redirect === 'string' ? redirect : '/surveys')
  } catch (error: any) {
    ElMessage.error(error?.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-brand">SurveyStar</div>
      <p class="auth-subtitle">创建、发布和分析你的问卷</p>

      <el-form @submit.prevent="submit">
        <el-form-item>
          <el-input
            v-model="username"
            placeholder="用户名"
            size="large"
            autocomplete="username"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password"
            type="password"
            placeholder="密码"
            size="large"
            show-password
            autocomplete="current-password"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          class="auth-submit"
          :loading="loading"
          @click="submit"
        >
          登录
        </el-button>
      </el-form>

      <div v-if="allowRegistration" class="auth-footer">
        还没有账号？
        <router-link to="/register">去注册</router-link>
      </div>
      <div v-else class="auth-footer muted">暂未开放注册</div>
    </div>
  </div>
</template>

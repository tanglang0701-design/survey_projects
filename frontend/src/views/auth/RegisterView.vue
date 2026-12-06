<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { publicApi } from '@/api/public'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const allowRegistration = ref(true)
const configLoaded = ref(false)
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const displayName = ref('')
const loading = ref(false)

onMounted(async () => {
  try {
    const response = await publicApi.config()
    allowRegistration.value = response.data.allow_registration
  } catch {
    allowRegistration.value = true
  } finally {
    configLoaded.value = true
  }
})

async function submit() {
  if (!/^[A-Za-z0-9_]{3,32}$/.test(username.value.trim())) {
    ElMessage.warning('用户名需为 3–32 位字母、数字或下划线')
    return
  }
  if (password.value.length < 8) {
    ElMessage.warning('密码至少 8 位')
    return
  }
  if (password.value !== confirmPassword.value) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }

  loading.value = true
  try {
    await auth.register({
      username: username.value.trim(),
      password: password.value,
      display_name: displayName.value.trim() || undefined,
    })
    ElMessage.success('注册成功')
    router.push('/surveys')
  } catch (error: any) {
    ElMessage.error(error?.message || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-brand">创建账号</div>

      <el-alert
        v-if="configLoaded && !allowRegistration"
        title="暂未开放注册"
        type="warning"
        :closable="false"
        show-icon
      />

      <el-form v-else @submit.prevent="submit">
        <el-form-item>
          <el-input
            v-model="username"
            placeholder="用户名（3–32 位字母、数字、下划线）"
            size="large"
            autocomplete="username"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password"
            type="password"
            placeholder="密码（至少 8 位）"
            size="large"
            show-password
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="confirmPassword"
            type="password"
            placeholder="确认密码"
            size="large"
            show-password
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="displayName"
            placeholder="展示名称（可选）"
            size="large"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          class="auth-submit"
          :loading="loading"
          @click="submit"
        >
          注册并登录
        </el-button>
      </el-form>

      <div class="auth-footer">
        已有账号？
        <router-link to="/login">去登录</router-link>
      </div>
    </div>
  </div>
</template>

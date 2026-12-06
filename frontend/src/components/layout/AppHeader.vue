<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const displayName = computed(
  () => auth.user?.display_name || auth.user?.username || '用户',
)

const dialogVisible = ref(false)
const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const saving = ref(false)

function handleCommand(command: string) {
  if (command === 'logout') {
    auth.logout()
    router.push('/login')
  }
  if (command === 'password') {
    oldPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    dialogVisible.value = true
  }
}

async function submitPassword() {
  if (!oldPassword.value || !newPassword.value) {
    ElMessage.warning('请填写旧密码和新密码')
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  saving.value = true
  try {
    await auth.changePassword({
      old_password: oldPassword.value,
      new_password: newPassword.value,
    })
    dialogVisible.value = false
    ElMessage.success('密码已修改，请重新登录')
    router.push('/login')
  } catch (error: any) {
    ElMessage.error(error?.message || '修改失败')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <header class="app-header">
    <div class="app-header-inner">
      <router-link class="brand" to="/surveys">SurveyStar</router-link>

      <router-link
        class="agent-entry-link"
        to="/agent-entry"
        title="进入 SurveyStar AI 助手"
      >
        <img
          class="agent-entry-mascot"
          src="/agent-mascot.svg"
          alt=""
          aria-hidden="true"
        />
        <span>AI 助手</span>
      </router-link>

      <nav class="app-nav">
        <router-link to="/surveys">我的问卷</router-link>
        <router-link to="/surveys/new">新建</router-link>
        <router-link to="/ai-points">AI 点数</router-link>
        <router-link to="/tokens">API Token</router-link>
        <router-link to="/help">帮助</router-link>
      </nav>

      <el-dropdown v-if="auth.user" trigger="click" @command="handleCommand">
        <span class="user-trigger">
          {{ displayName }}
          <span class="user-caret">▾</span>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="password">修改密码</el-dropdown-item>
            <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
      <router-link v-else class="login-link" to="/login">登录</router-link>
    </div>
  </header>

  <el-dialog v-model="dialogVisible" title="修改密码" width="420px">
    <el-form label-width="80px">
      <el-form-item label="旧密码">
        <el-input v-model="oldPassword" type="password" show-password />
      </el-form-item>
      <el-form-item label="新密码">
        <el-input v-model="newPassword" type="password" show-password />
      </el-form-item>
      <el-form-item label="确认密码">
        <el-input v-model="confirmPassword" type="password" show-password />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submitPassword">
        保存
      </el-button>
    </template>
  </el-dialog>
</template>

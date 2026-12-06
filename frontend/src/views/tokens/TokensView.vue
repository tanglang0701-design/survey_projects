<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { tokensApi } from '@/api/tokens'
import { formatDateTime } from '@/utils/format'
import type { ApiToken, ApiTokenCreated } from '@/types'

const items = ref<ApiToken[]>([])
const loading = ref(false)
const saving = ref(false)

const createVisible = ref(false)
const tokenName = ref('Claude Code')
const expiresInDays = ref<number | null>(90)
const created = ref<ApiTokenCreated | null>(null)
const createdVisible = ref(false)

const expiresOptions = [
  { label: '90 天', value: 90 },
  { label: '180 天', value: 180 },
  { label: '365 天', value: 365 },
  { label: '长期有效', value: 0 },
]

const activeCount = computed(
  () => items.value.filter((item) => !item.revoked_at).length,
)

function statusOf(token: ApiToken) {
  if (token.revoked_at) return { label: '已吊销', type: 'info' as const }
  if (token.expires_at && new Date(token.expires_at).getTime() <= Date.now()) {
    return { label: '已过期', type: 'danger' as const }
  }
  return { label: '有效', type: 'success' as const }
}

async function load() {
  loading.value = true
  try {
    const response = await tokensApi.list()
    items.value = response.data.items
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  tokenName.value = 'Claude Code'
  expiresInDays.value = 90
  createVisible.value = true
}

async function submitCreate() {
  if (!tokenName.value.trim()) {
    ElMessage.warning('请填写 Token 名称')
    return
  }
  saving.value = true
  try {
    const response = await tokensApi.create({
      name: tokenName.value.trim(),
      expires_in_days: expiresInDays.value === 0 ? null : expiresInDays.value,
    })
    created.value = response.data
    createVisible.value = false
    createdVisible.value = true
    await load()
  } catch (error: any) {
    ElMessage.error(error?.message || '创建失败')
  } finally {
    saving.value = false
  }
}

async function copyToken() {
  if (!created.value) return
  try {
    await navigator.clipboard.writeText(created.value.token)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.warning('复制失败，请手动选择文本复制')
  }
}

async function revoke(token: ApiToken) {
  try {
    await ElMessageBox.confirm(
      `吊销后使用该 Token 的客户端会立即失效，确定吊销「${token.name}」吗？`,
      '吊销 Token',
      { type: 'warning', confirmButtonText: '吊销', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await tokensApi.revoke(token.id)
    ElMessage.success('已吊销')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.message || '吊销失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page-container">
    <div class="page-heading">
      <div>
        <h1>API Token</h1>
        <p class="page-subtitle">
          用于 Claude Code 等 MCP 客户端访问 SurveyStar。Token 只在创建时显示一次，请妥善保存。
        </p>
      </div>
      <el-button type="primary" @click="openCreate">创建 Token</el-button>
    </div>

    <el-alert
      title="不要把 Token 提交到代码仓库或发到公开渠道。怀疑泄露时请立即吊销。"
      type="warning"
      :closable="false"
      show-icon
      class="ai-points-alert"
    />

    <el-card shadow="never">
      <div class="token-summary">有效 Token：{{ activeCount }} 个</div>
      <el-table
        v-loading="loading"
        :data="items"
        empty-text="暂无 Token"
      >
        <el-table-column prop="name" label="名称" min-width="140" />
        <el-table-column label="前缀" width="140">
          <template #default="{ row }">
            <code>{{ row.token_prefix }}…</code>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusOf(row).type" size="small">
              {{ statusOf(row).label }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="过期时间" width="180">
          <template #default="{ row }">
            {{ row.expires_at ? formatDateTime(row.expires_at) : '长期有效' }}
          </template>
        </el-table-column>
        <el-table-column label="最后使用" width="180">
          <template #default="{ row }">
            {{ row.last_used_at ? formatDateTime(row.last_used_at) : '未使用' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button
              v-if="!row.revoked_at"
              link
              type="danger"
              @click="revoke(row)"
            >
              吊销
            </el-button>
            <span v-else>—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="createVisible" title="创建 API Token" width="440px">
      <el-form label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="tokenName" maxlength="64" placeholder="例如：Claude Code" />
        </el-form-item>
        <el-form-item label="有效期">
          <el-select v-model="expiresInDays" style="width: 100%">
            <el-option
              v-for="option in expiresOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitCreate">
          创建
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="createdVisible" title="Token 创建成功" width="560px">
      <el-alert
        title="这是明文 Token 唯一一次展示，关闭后无法再次查看。"
        type="warning"
        :closable="false"
        show-icon
      />
      <div class="token-value">{{ created?.token }}</div>
      <template #footer>
        <el-button @click="copyToken">复制</el-button>
        <el-button type="primary" @click="createdVisible = false">我已保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.token-summary {
  margin-bottom: 12px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.token-value {
  margin-top: 16px;
  padding: 12px;
  border-radius: 6px;
  background: var(--el-fill-color-light);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 13px;
  word-break: break-all;
  user-select: all;
}
</style>

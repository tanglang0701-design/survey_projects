<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { aiPointsApi } from '@/api/aiPoints'
import { formatDateTime } from '@/utils/format'
import type { AIPointTransaction } from '@/types'

const balance = ref(0)
const items = ref<AIPointTransaction[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const response = await aiPointsApi.list({
      page: page.value,
      page_size: pageSize.value,
    })
    balance.value = response.data.balance
    items.value = response.data.items
    total.value = response.data.total
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function changePage(value: number) {
  page.value = value
  load()
}

function changePageSize(value: number) {
  pageSize.value = value
  page.value = 1
  load()
}

onMounted(load)
</script>

<template>
  <div class="page-container">
    <div class="page-heading">
      <div>
        <h1>AI 点数</h1>
        <p class="page-subtitle">查看余额与消费记录</p>
      </div>
    </div>

    <div class="ai-points-summary">
      <el-card shadow="never">
        <div class="stat-label">可用 AI 点数</div>
        <div class="stat-value">{{ balance }}</div>
      </el-card>
      <el-card shadow="never">
        <div class="stat-label">消费记录</div>
        <div class="stat-value small">{{ total }} 条</div>
      </el-card>
    </div>

    <el-alert
      title="新用户注册赠送 1000 点；Agent 对话按实际 token 扣点；购买点数暂未开放。"
      type="info"
      :closable="false"
      show-icon
      class="ai-points-alert"
    />

    <el-card shadow="never">
      <el-table
        v-loading="loading"
        :data="items"
        empty-text="暂无 AI 点数消费记录"
      >
        <el-table-column label="时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="点数变动" width="120">
          <template #default="{ row }">
            <span :class="row.type === 'grant' ? 'ai-points-grant' : 'ai-points-cost'">
              {{ row.type === 'grant' ? '+' : '-' }}{{ row.points }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="事项" min-width="240" />
      </el-table>

      <div class="pagination-row">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          layout="total, sizes, prev, pager, next"
          :total="total"
          :page-sizes="[10, 20, 50]"
          @current-change="changePage"
          @size-change="changePageSize"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import { surveyApi } from '@/api/surveys'
import StatusTag from '@/components/common/StatusTag.vue'
import TypeTag from '@/components/common/TypeTag.vue'
import { formatDateTime } from '@/utils/format'
import type { SurveyListItem, SurveyStatus, SurveyType } from '@/types'

const router = useRouter()

const items = ref<SurveyListItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
const type = ref<SurveyType | ''>('')
const status = ref<SurveyStatus | ''>('')
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const response = await surveyApi.list({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value.trim() || undefined,
      type: type.value || undefined,
      status: status.value || undefined,
    })
    items.value = response.data.items
    total.value = response.data.total
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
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

function resetFilters() {
  keyword.value = ''
  type.value = ''
  status.value = ''
  page.value = 1
  load()
}

function edit(row: SurveyListItem) {
  router.push(
    row.type === 'normal' ? `/surveys/${row.id}/edit` : `/surveys/${row.id}/webpage`,
  )
}

function stats(row: SurveyListItem) {
  router.push(`/surveys/${row.id}/stats`)
}

async function copyLink(row: SurveyListItem) {
  try {
    await navigator.clipboard.writeText(row.public_url)
    ElMessage.success('链接已复制')
  } catch {
    ElMessage.error('复制失败，请手动复制')
  }
}

function openContent(row: SurveyListItem) {
  window.open(row.public_url, '_blank')
}

async function publish(row: SurveyListItem) {
  const message =
    row.type === 'normal'
      ? '发布后普通问卷的题目结构将不可修改，确定发布吗？'
      : '发布后可通过公开链接访问，确定发布吗？'
  try {
    await ElMessageBox.confirm(message, '发布确认', {
      type: 'warning',
      confirmButtonText: '发布',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await surveyApi.publish(row.id)
    ElMessage.success('已发布')
    load()
  } catch (error: any) {
    ElMessage.error(error?.message || '发布失败')
  }
}

async function close(row: SurveyListItem) {
  try {
    await ElMessageBox.confirm(
      '关闭后将不再接受新的提交，确定关闭吗？',
      '关闭确认',
      { type: 'warning', confirmButtonText: '关闭', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await surveyApi.close(row.id)
    ElMessage.success('已关闭')
    load()
  } catch (error: any) {
    ElMessage.error(error?.message || '关闭失败')
  }
}

async function remove(row: SurveyListItem) {
  try {
    await ElMessageBox.confirm(
      '删除后不可恢复，确定删除这份草稿吗？',
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await surveyApi.remove(row.id)
    ElMessage.success('已删除')
    if (items.value.length === 1 && page.value > 1) page.value -= 1
    load()
  } catch (error: any) {
    ElMessage.error(error?.message || '删除失败')
  }
}

async function clearAll() {
  if (!total.value) return
  let input: string
  try {
    const result = await ElMessageBox.prompt(
      `将删除你账号下的全部 ${total.value} 份内容（含进行中和已结束），公众链接会立即失效，且不可恢复。请输入“清空”确认。`,
      '清空所有内容',
      {
        type: 'warning',
        confirmButtonText: '确认清空',
        cancelButtonText: '取消',
        inputPlaceholder: '清空',
        inputValidator: (value) => value === '清空' || '请输入“清空”两个字',
      },
    )
    input = result.value
  } catch {
    return
  }
  if (input !== '清空') return
  try {
    const response = await surveyApi.removeAll()
    ElMessage.success(`已清空 ${response.data.deleted} 份内容`)
    page.value = 1
    load()
  } catch (error: any) {
    ElMessage.error(error?.message || '清空失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page-container">
    <div class="page-heading">
      <div>
        <h1>我的问卷</h1>
        <p class="page-subtitle">创建普通问卷或网页，发布后分享链接</p>
      </div>
      <div class="page-heading-actions">
        <el-button
          v-if="total > 0"
          type="danger"
          plain
          @click="clearAll"
        >
          清空所有
        </el-button>
        <el-button type="primary" @click="router.push('/surveys/new')">
          新建
        </el-button>
      </div>
    </div>

    <el-card shadow="never" class="filter-card">
      <div class="filters">
        <el-input
          v-model="keyword"
          placeholder="搜索标题"
          clearable
          style="width: 220px"
          @keyup.enter="search"
        />
        <el-select v-model="type" placeholder="全部类型" clearable style="width: 140px">
          <el-option label="普通问卷" value="normal" />
          <el-option label="网页" value="webpage" />
        </el-select>
        <el-select v-model="status" placeholder="全部状态" clearable style="width: 140px">
          <el-option label="草稿" value="draft" />
          <el-option label="进行中" value="published" />
          <el-option label="已结束" value="closed" />
        </el-select>
        <el-button type="primary" @click="search">搜索</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </el-card>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="items" empty-text="还没有内容，点击右上角新建">
        <el-table-column prop="title" label="标题" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="table-title" @click="edit(row)">{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="110">
          <template #default="{ row }">
            <TypeTag :type="row.type" />
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <StatusTag :status="row.status" />
          </template>
        </el-table-column>
        <el-table-column label="答卷/访问" width="110">
          <template #default="{ row }">
            {{ row.type === 'normal' ? row.response_count : row.view_count }}
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="截止时间" width="160">
          <template #default="{ row }">
            {{ formatDateTime(row.closes_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="330" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="edit(row)">编辑</el-button>

            <el-button
              v-if="row.type === 'normal'"
              link
              type="primary"
              @click="stats(row)"
            >
              统计
            </el-button>

            <el-button
              v-if="row.status === 'published'"
              link
              type="primary"
              @click="copyLink(row)"
            >
              复制链接
            </el-button>

            <el-button
              v-if="row.type === 'webpage' && row.status === 'published'"
              link
              type="primary"
              @click="openContent(row)"
            >
              访问
            </el-button>

            <el-button
              v-if="row.status === 'draft'"
              link
              type="success"
              @click="publish(row)"
            >
              发布
            </el-button>

            <el-button
              v-if="row.status === 'published'"
              link
              type="warning"
              @click="close(row)"
            >
              关闭
            </el-button>

            <el-button
              v-if="row.status === 'draft'"
              link
              type="danger"
              @click="remove(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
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

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { surveyApi } from '@/api/surveys'
import { formatDateTime } from '@/utils/format'
import type { TextAnswer } from '@/types'

const props = defineProps<{
  surveyId: number
  questionId: number
  total: number
}>()

const open = ref(false)
const loading = ref(false)
const items = ref<TextAnswer[]>([])
const page = ref(1)
const pageSize = ref(20)
const totalCount = ref(props.total)

watch(
  () => props.total,
  (value) => {
    totalCount.value = value
  },
)

async function load(targetPage = 1) {
  loading.value = true
  try {
    const response = await surveyApi.textAnswers(
      props.surveyId,
      props.questionId,
      { page: targetPage, page_size: pageSize.value },
    )
    items.value = response.data.items
    totalCount.value = response.data.total
    page.value = targetPage
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function toggle() {
  open.value = !open.value
  if (open.value && !items.value.length) load(1)
}
</script>

<template>
  <div class="text-answers">
    <el-button link type="primary" @click="toggle">
      {{ open ? '收起文本答案' : `查看文本答案（${totalCount}）` }}
    </el-button>

    <div v-if="open" v-loading="loading" class="text-answer-panel">
      <div
        v-for="item in items"
        :key="item.answer_id"
        class="text-answer-item"
      >
        <div class="text-answer-content">{{ item.text_value }}</div>
        <div class="text-answer-time">
          {{ formatDateTime(item.submitted_at) }}
        </div>
      </div>

      <el-empty
        v-if="!loading && !items.length"
        description="暂无文本答案"
      />

      <el-pagination
        v-if="totalCount > pageSize"
        layout="prev, pager, next"
        :total="totalCount"
        :page-size="pageSize"
        :current-page="page"
        @current-change="load"
      />
    </div>
  </div>
</template>

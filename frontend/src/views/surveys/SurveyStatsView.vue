<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { downloadSurveyExport, surveyApi } from '@/api/surveys'
import StatusTag from '@/components/common/StatusTag.vue'
import OptionBarChart from '@/components/stats/OptionBarChart.vue'
import RatingChart from '@/components/stats/RatingChart.vue'
import TextAnswerList from '@/components/stats/TextAnswerList.vue'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const surveyId = Number(route.params.id)

const stats = ref<any>(null)
const loading = ref(true)
const error = ref('')
const exporting = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const response = await surveyApi.stats(surveyId)
    stats.value = response.data
  } catch (e: any) {
    if (e?.status === 409) {
      error.value = 'webpage'
    } else {
      error.value = e?.message || '加载统计失败'
    }
  } finally {
    loading.value = false
  }
}

async function exportFile(format: 'csv' | 'xlsx') {
  exporting.value = format
  try {
    await downloadSurveyExport(surveyId, format)
  } catch (e: any) {
    ElMessage.error(e?.message || '导出失败')
  } finally {
    exporting.value = ''
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-container">
    <el-result
      v-if="error === 'webpage'"
      icon="info"
      title="网页类型没有答卷统计"
      sub-title="网页类型只用于展示内容，不收集答卷"
    >
      <template #extra>
        <el-button type="primary" @click="router.push('/surveys')">
          返回我的问卷
        </el-button>
      </template>
    </el-result>

    <el-alert
      v-else-if="error"
      :title="error"
      type="error"
      :closable="false"
      show-icon
    />

    <template v-else-if="stats">
      <div class="page-heading">
        <div>
          <div class="stats-title-row">
            <h1>{{ stats.survey.title }}</h1>
            <StatusTag :status="stats.survey.status" />
          </div>
          <p class="page-subtitle">统计结果</p>
        </div>
        <div class="stats-actions">
          <el-button @click="load">刷新</el-button>
          <el-button
            :loading="exporting === 'csv'"
            @click="exportFile('csv')"
          >
            导出 CSV
          </el-button>
          <el-button
            :loading="exporting === 'xlsx'"
            @click="exportFile('xlsx')"
          >
            导出 XLSX
          </el-button>
        </div>
      </div>

      <div class="stats-cards">
        <el-card shadow="never">
          <div class="stat-label">回收总数</div>
          <div class="stat-value">{{ stats.survey.response_count }}</div>
        </el-card>
        <el-card shadow="never">
          <div class="stat-label">最近提交</div>
          <div class="stat-value small">
            {{ formatDateTime(stats.survey.last_submitted_at) }}
          </div>
        </el-card>
        <el-card shadow="never">
          <div class="stat-label">状态</div>
          <div class="stat-value small">
            <StatusTag :status="stats.survey.status" />
          </div>
        </el-card>
      </div>

      <el-empty
        v-if="!stats.survey.response_count"
        description="还没有答卷，发布并分享链接后这里会出现统计"
      />

      <el-card
        v-for="(question, index) in stats.questions"
        :key="question.id"
        shadow="never"
        class="stats-question-card"
      >
        <div class="stats-question-title">
          第 {{ index + 1 }} 题 · {{ question.title }}
        </div>
        <div class="stats-question-meta">
          作答人数：{{ question.answered_count }}
        </div>

        <OptionBarChart
          v-if="
            question.type === 'single_choice' ||
            question.type === 'multiple_choice'
          "
          :options="question.options"
          :multiple="question.type === 'multiple_choice'"
        />

        <RatingChart
          v-else-if="question.type === 'rating'"
          :distribution="question.distribution"
          :average="question.average"
        />

        <TextAnswerList
          v-else-if="question.type === 'text'"
          :survey-id="surveyId"
          :question-id="question.id"
          :total="question.text_total"
        />
      </el-card>
    </template>
  </div>
</template>

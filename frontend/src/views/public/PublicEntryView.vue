<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'

import { publicApi } from '@/api/public'
import HtmlSandboxFrame from '@/components/html/HtmlSandboxFrame.vue'
import QuestionRenderer from '@/components/survey/QuestionRenderer.vue'
import { createSubmissionToken } from '@/utils/uuid'
import { hasAnswer, validateAnswer } from '@/utils/validation'
import type { AnswerValue } from '@/types'

const route = useRoute()
const slug = String(route.params.slug)

const loading = ref(true)
const errorStatus = ref(0)
const content = ref<any>(null)
const closed = ref(false)
const submitted = ref(false)
const submitting = ref(false)

const form = reactive<Record<number, AnswerValue>>({})
const errors = reactive<Record<number, string>>({})
const startedAt = ref(Date.now())
const submissionToken = createSubmissionToken()

const questions = computed(() => {
  if (
    content.value?.type !== 'normal' ||
    content.value.status !== 'published' ||
    closed.value
  ) {
    return []
  }
  return content.value.questions as any[]
})

const thankYouText = computed(
  () => content.value?.settings?.thank_you_text || '感谢您的参与！',
)
const footerText = computed(() => content.value?.settings?.footer_text || '')

async function load() {
  loading.value = true
  try {
    const response = await publicApi.content(slug)
    content.value = response.data
    if (response.data.status === 'closed') {
      closed.value = true
    }
    startedAt.value = Date.now()
  } catch (error: any) {
    errorStatus.value = error?.status === 404 ? 404 : 500
  } finally {
    loading.value = false
  }
}

function validateAll(): boolean {
  let firstErrorId: number | null = null
  for (const question of questions.value) {
    const message = validateAnswer(question, form[question.id])
    if (message) {
      errors[question.id] = message
      firstErrorId ??= question.id
    } else {
      delete errors[question.id]
    }
  }

  if (firstErrorId != null) {
    document.getElementById(`q-${firstErrorId}`)?.scrollIntoView({
      behavior: 'smooth',
      block: 'center',
    })
    return false
  }
  return true
}

async function submit() {
  if (!validateAll()) return
  submitting.value = true
  try {
    const answers = questions.value
      .filter((question) => hasAnswer(form[question.id]))
      .map((question) => ({
        question_id: question.id,
        ...form[question.id],
      }))

    const duration = Math.min(
      Math.max(Math.round((Date.now() - startedAt.value) / 1000), 0),
      86400,
    )

    await publicApi.submit(slug, {
      submission_token: submissionToken,
      duration_seconds: duration,
      answers,
    })
    submitted.value = true
  } catch (error: any) {
    if (error?.status === 409) {
      closed.value = true
    } else {
      ElMessage.error(error?.message || '提交失败')
    }
  } finally {
    submitting.value = false
  }
}

// 公开作答页/网页页签标题使用内容标题，便于分享和浏览器历史识别。
watch(
  () => content.value?.title,
  (title) => {
    if (title) document.title = title
  },
)

onUnmounted(() => {
  document.title = 'SurveyStar'
})

onMounted(load)
</script>

<template>
  <div v-if="loading" class="center-page">
    <el-skeleton :rows="6" animated style="width: min(640px, 90vw)" />
  </div>

  <div v-else-if="errorStatus === 404" class="center-page">
    <el-result
      icon="warning"
      title="内容不存在或未发布"
      sub-title="请确认链接是否正确"
    />
  </div>

  <div v-else-if="errorStatus" class="center-page">
    <el-result icon="error" title="加载失败" sub-title="请稍后重试" />
  </div>

  <div v-else-if="closed" class="center-page">
    <el-result
      icon="info"
      title="内容已结束"
      :sub-title="
        content?.type === 'webpage' ? '页面已关闭' : '问卷已停止收集'
      "
    />
  </div>

  <div v-else-if="content?.type === 'webpage'" class="webpage-shell">
    <HtmlSandboxFrame
      :src="content.raw_url"
      title="网页内容"
      height="100%"
    />
  </div>

  <div v-else-if="content?.type === 'normal'" class="public-page">
    <template v-if="submitted">
      <el-result icon="success" title="提交成功" :sub-title="thankYouText" />
    </template>

    <template v-else>
      <h1 class="public-title">{{ content.title }}</h1>
      <p v-if="content.description" class="public-description">
        {{ content.description }}
      </p>

      <QuestionRenderer
        v-for="question in questions"
        :key="question.id"
        :question="question"
        :model-value="form[question.id]"
        :error="errors[question.id]"
        @update:model-value="(value) => (form[question.id] = value)"
      />

      <el-button
        type="primary"
        size="large"
        class="public-submit"
        :loading="submitting"
        @click="submit"
      >
        提交
      </el-button>

      <div v-if="footerText" class="public-footer">{{ footerText }}</div>
    </template>
  </div>
</template>

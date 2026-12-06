<script setup lang="ts">
import { reactive } from 'vue'

import QuestionRenderer from './QuestionRenderer.vue'

const props = defineProps<{
  survey: any
}>()

const answers = reactive<Record<string, any>>({})

function questionKey(question: any): string {
  return String(question.clientId ?? question.id)
}

function previewQuestion(question: any) {
  return {
    ...question,
    id: question.id ?? question.clientId,
  }
}
</script>

<template>
  <div class="survey-preview">
    <h1 class="public-title">{{ props.survey.title || '未命名问卷' }}</h1>
    <p v-if="props.survey.description" class="public-description">
      {{ props.survey.description }}
    </p>

    <QuestionRenderer
      v-for="question in props.survey.questions"
      :key="questionKey(question)"
      :question="previewQuestion(question)"
      :model-value="answers[questionKey(question)]"
      disabled
      @update:model-value="(value) => (answers[questionKey(question)] = value)"
    />

    <el-button type="primary" disabled class="preview-submit">提交</el-button>
  </div>
</template>

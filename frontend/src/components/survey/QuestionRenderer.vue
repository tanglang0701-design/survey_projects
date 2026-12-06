<script setup lang="ts">
import { computed } from 'vue'

import type { AnswerValue } from '@/types'

const props = defineProps<{
  question: any
  modelValue?: AnswerValue
  error?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: AnswerValue]
}>()

const settings = computed(() => props.question.settings || {})

const singleValue = computed({
  get: () => props.modelValue?.option_ids?.[0] ?? undefined,
  set: (value: number | undefined) => {
    emit('update:modelValue', {
      option_ids: value == null ? [] : [value],
    })
  },
})

const multiValue = computed({
  get: () => props.modelValue?.option_ids ?? [],
  set: (value: number[]) => {
    emit('update:modelValue', { option_ids: value })
  },
})

const textValue = computed({
  get: () => props.modelValue?.text_value ?? '',
  set: (value: string) => {
    emit('update:modelValue', { text_value: value })
  },
})

const ratingValue = computed({
  get: () => props.modelValue?.number_value ?? 0,
  set: (value: number) => {
    emit('update:modelValue', {
      number_value: value > 0 ? value : undefined,
    })
  },
})

const maxLength = computed(() => Number(settings.value.max_length ?? 200))
const multiline = computed(() => Boolean(settings.value.multiline))
const ratingMax = computed(() => Number(settings.value.max ?? 5))
</script>

<template>
  <div :id="`q-${question.id}`" class="question-block">
    <div class="question-title">
      {{ question.title || '未命名题目' }}
      <span v-if="question.required" class="required-mark">*</span>
    </div>
    <div v-if="question.description" class="question-description">
      {{ question.description }}
    </div>

    <el-radio-group
      v-if="question.type === 'single_choice'"
      v-model="singleValue"
      :disabled="disabled"
      class="choice-list"
    >
      <el-radio
        v-for="option in question.options"
        :key="option.id"
        :value="option.id"
      >
        {{ option.label }}
      </el-radio>
    </el-radio-group>

    <el-checkbox-group
      v-else-if="question.type === 'multiple_choice'"
      v-model="multiValue"
      :disabled="disabled"
      class="choice-list"
    >
      <el-checkbox
        v-for="option in question.options"
        :key="option.id"
        :value="option.id"
      >
        {{ option.label }}
      </el-checkbox>
    </el-checkbox-group>

    <el-input
      v-else-if="question.type === 'text'"
      v-model="textValue"
      :type="multiline ? 'textarea' : 'text'"
      :rows="multiline ? 4 : undefined"
      :maxlength="maxLength"
      show-word-limit
      :placeholder="settings.placeholder || '请输入'"
      :disabled="disabled"
    />

    <div v-else-if="question.type === 'rating'" class="rating-row">
      <el-rate
        v-model="ratingValue"
        :max="ratingMax"
        :disabled="disabled"
      />
      <span class="rating-labels">
        {{ settings.min_label || '' }}
        <span v-if="settings.min_label || settings.max_label"> / </span>
        {{ settings.max_label || '' }}
      </span>
    </div>

    <div v-if="error" class="question-error">{{ error }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import type { SurveyStatus } from '@/types'

const props = defineProps<{ status: SurveyStatus }>()

const label = computed(() => {
  if (props.status === 'draft') return '草稿'
  if (props.status === 'published') return '进行中'
  return '已结束'
})

const type = computed(() => {
  if (props.status === 'draft') return 'info'
  if (props.status === 'published') return 'success'
  return 'info'
})
</script>

<template>
  <el-tag :type="type" size="small">{{ label }}</el-tag>
</template>

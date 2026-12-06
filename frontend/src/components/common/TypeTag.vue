<script setup lang="ts">
import { computed } from 'vue'

import type { SurveyType } from '@/types'

const props = defineProps<{ type: SurveyType }>()

const label = computed(() => (props.type === 'webpage' ? '网页' : '普通问卷'))
</script>

<template>
  <el-tag size="small" :type="type === 'webpage' ? 'warning' : 'primary'">
    {{ label }}
  </el-tag>
</template>

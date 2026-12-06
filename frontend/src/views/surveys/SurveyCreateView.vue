<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { surveyApi } from '@/api/surveys'
import type { SurveyType } from '@/types'

const router = useRouter()

const type = ref<SurveyType>('normal')
const title = ref('')
const description = ref('')
const creating = ref(false)

async function create() {
  if (!title.value.trim()) {
    ElMessage.warning('请填写标题')
    return
  }
  creating.value = true
  try {
    const response = await surveyApi.create({
      type: type.value,
      title: title.value.trim(),
      description: description.value.trim(),
    })
    ElMessage.success('已创建')
    router.push(
      type.value === 'normal'
        ? `/surveys/${response.data.id}/edit`
        : `/surveys/${response.data.id}/webpage`,
    )
  } catch (error: any) {
    ElMessage.error(error?.message || '创建失败')
  } finally {
    creating.value = false
  }
}
</script>

<template>
  <div class="page-container narrow">
    <div class="page-heading">
      <div>
        <h1>新建内容</h1>
        <p class="page-subtitle">先选择类型，创建后不可更改</p>
      </div>
    </div>

    <div class="type-cards">
      <div
        class="type-card"
        :class="{ active: type === 'normal' }"
        @click="type = 'normal'"
      >
        <div class="type-card-title">普通问卷</div>
        <p>单选、多选、填空、评分；发布后收集答卷并统计。</p>
      </div>
      <div
        class="type-card"
        :class="{ active: type === 'webpage' }"
        @click="type = 'webpage'"
      >
        <div class="type-card-title">网页</div>
        <p>粘贴一段完整 HTML，发布后作为一个网页展示。</p>
      </div>
    </div>

    <el-card shadow="never">
      <el-form label-width="70px">
        <el-form-item label="标题" required>
          <el-input
            v-model="title"
            maxlength="200"
            show-word-limit
            placeholder="例如：活动满意度调查"
          />
        </el-form-item>
        <el-form-item label="说明">
          <el-input
            v-model="description"
            type="textarea"
            :rows="3"
            maxlength="2000"
            show-word-limit
            placeholder="选填"
          />
        </el-form-item>
      </el-form>

      <div class="form-actions">
        <el-button @click="router.push('/surveys')">取消</el-button>
        <el-button type="primary" :loading="creating" @click="create">
          创建并编辑
        </el-button>
      </div>
    </el-card>
  </div>
</template>

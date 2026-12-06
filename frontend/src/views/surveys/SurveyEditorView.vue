<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'

import { surveyApi } from '@/api/surveys'
import StatusTag from '@/components/common/StatusTag.vue'
import SurveyPreview from '@/components/survey/SurveyPreview.vue'
import { useUnsavedChanges } from '@/composables/useUnsavedChanges'
import { createClientId } from '@/utils/uuid'
import { validateDraftForPublish } from '@/utils/validation'
import type {
  QuestionType,
  SurveyDetail,
  SurveySettings,
} from '@/types'

interface DraftOption {
  clientId: string
  label: string
}

interface DraftQuestion {
  clientId: string
  type: QuestionType
  title: string
  description: string
  required: boolean
  settings: Record<string, any>
  options: DraftOption[]
}

const route = useRoute()
const router = useRouter()
const surveyId = Number(route.params.id)

const loading = ref(true)
const saving = ref(false)
const publishing = ref(false)
const detail = ref<SurveyDetail | null>(null)
const title = ref('')
const description = ref('')
const closesAt = ref<string | null>(null)
const settings = reactive<SurveySettings>({
  thank_you_text: '感谢您的参与！',
  footer_text: '',
})
const questions = ref<DraftQuestion[]>([])
const snapshot = ref('')
const previewVisible = ref(false)

const isLocked = computed(
  () => Boolean(detail.value && detail.value.status !== 'draft'),
)

const isDirty = computed(
  () => JSON.stringify(toPayload()) !== snapshot.value,
)

function newOption(label = ''): DraftOption {
  return { clientId: createClientId(), label }
}

function defaultSettings(type: QuestionType): Record<string, any> {
  if (type === 'multiple_choice') {
    return { min_selected: 1, max_selected: null }
  }
  if (type === 'text') {
    return { multiline: false, max_length: 200, placeholder: '' }
  }
  if (type === 'rating') {
    return { max: 5, min_label: '', max_label: '' }
  }
  return {}
}

function newQuestion(type: QuestionType): DraftQuestion {
  return {
    clientId: createClientId(),
    type,
    title: '',
    description: '',
    required: false,
    settings: defaultSettings(type),
    options:
      type === 'single_choice' || type === 'multiple_choice'
        ? [newOption(), newOption()]
        : [],
  }
}

function onTypeChange(question: DraftQuestion) {
  question.settings = defaultSettings(question.type)
  question.options =
    question.type === 'single_choice' || question.type === 'multiple_choice'
      ? [newOption(), newOption()]
      : []
}

function toPayload() {
  const payload: any = {
    title: title.value.trim(),
    description: description.value,
    closes_at: closesAt.value
      ? dayjs(closesAt.value).toISOString()
      : null,
    settings: { ...settings },
  }

  if (!isLocked.value) {
    payload.questions = questions.value.map((question) => ({
      type: question.type,
      title: question.title,
      description: question.description,
      required: question.required,
      settings: question.settings,
      options:
        question.type === 'single_choice' ||
        question.type === 'multiple_choice'
          ? question.options.map((option) => ({ label: option.label }))
          : [],
    }))
  }

  return payload
}

function markClean() {
  snapshot.value = JSON.stringify(toPayload())
}

async function load() {
  loading.value = true
  try {
    const response = await surveyApi.detail(surveyId)
    const data = response.data
    if (data.type !== 'normal') {
      router.replace(`/surveys/${surveyId}/webpage`)
      return
    }

    detail.value = data
    title.value = data.title
    description.value = data.description
    closesAt.value = data.closes_at
      ? dayjs(data.closes_at).format('YYYY-MM-DDTHH:mm:ss')
      : null
    settings.thank_you_text =
      data.settings?.thank_you_text ?? '感谢您的参与！'
    settings.footer_text = data.settings?.footer_text ?? ''
    questions.value = data.questions.map((question) => ({
      clientId: createClientId(),
      type: question.type,
      title: question.title,
      description: question.description,
      required: question.required,
      settings: { ...(question.settings || {}) },
      options: question.options.map((option) => ({
        clientId: createClientId(),
        label: option.label,
      })),
    }))
    markClean()
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

async function save(showMessage = true): Promise<boolean> {
  saving.value = true
  try {
    const response = await surveyApi.update(surveyId, toPayload())
    detail.value = response.data
    markClean()
    if (showMessage) ElMessage.success('已保存')
    return true
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
    return false
  } finally {
    saving.value = false
  }
}

async function publish() {
  const errors = validateDraftForPublish({
    type: 'normal',
    title: title.value,
    description: description.value,
    questions: questions.value,
  })
  if (errors.length) {
    ElMessage.error(errors[0])
    return
  }

  try {
    await ElMessageBox.confirm(
      '发布后题目结构不可修改，确定发布吗？',
      '发布确认',
      { type: 'warning', confirmButtonText: '发布', cancelButtonText: '取消' },
    )
  } catch {
    return
  }

  publishing.value = true
  try {
    const ok = await save(false)
    if (!ok) return
    await surveyApi.publish(surveyId)
    await load()
    ElMessage.success('已发布')
  } catch (error: any) {
    ElMessage.error(error?.message || '发布失败')
  } finally {
    publishing.value = false
  }
}

async function closeSurvey() {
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
    await surveyApi.close(surveyId)
    await load()
    ElMessage.success('已关闭')
  } catch (error: any) {
    ElMessage.error(error?.message || '关闭失败')
  }
}

function addQuestion(type: QuestionType) {
  questions.value.push(newQuestion(type))
}

async function removeQuestion(index: number) {
  try {
    await ElMessageBox.confirm('确定删除这道题吗？', '删除确认', {
      type: 'warning',
    })
  } catch {
    return
  }
  questions.value.splice(index, 1)
}

function moveQuestion(index: number, delta: number) {
  const target = index + delta
  if (target < 0 || target >= questions.value.length) return
  const [item] = questions.value.splice(index, 1)
  questions.value.splice(target, 0, item)
}

function addOption(question: DraftQuestion) {
  question.options.push(newOption())
}

function removeOption(question: DraftQuestion, index: number) {
  question.options.splice(index, 1)
}

const previewSurvey = computed(() => ({
  title: title.value,
  description: description.value,
  questions: questions.value.map((question) => ({
    ...question,
    id: question.clientId,
  })),
}))

useUnsavedChanges(isDirty)
onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-container editor-page">
    <div class="editor-topbar">
      <el-button link @click="router.push('/surveys')">← 返回</el-button>
      <el-input
        v-model="title"
        class="title-input"
        maxlength="200"
        placeholder="问卷标题"
      />
      <StatusTag v-if="detail" :status="detail.status" />
      <el-button @click="previewVisible = true">预览</el-button>
      <el-button :loading="saving" @click="save()">保存</el-button>
      <el-button
        v-if="detail?.status === 'draft'"
        type="primary"
        :loading="publishing"
        @click="publish"
      >
        发布
      </el-button>
      <el-button
        v-if="detail?.status === 'published'"
        type="warning"
        plain
        @click="closeSurvey"
      >
        关闭
      </el-button>
    </div>

    <el-alert
      v-if="isLocked"
      :title="
        detail?.status === 'closed'
          ? '问卷已关闭：可查看统计和导出，题目不可修改'
          : '已发布：题目结构已锁定，标题、说明、截止时间和页脚仍可修改'
      "
      type="info"
      :closable="false"
      show-icon
      class="editor-alert"
    />

    <el-card shadow="never" class="editor-meta">
      <el-form label-width="80px">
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
        <el-form-item label="截止时间">
          <el-date-picker
            v-model="closesAt"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="不设置则不自动截止"
            clearable
          />
        </el-form-item>
        <el-form-item label="感谢语">
          <el-input
            v-model="settings.thank_you_text"
            maxlength="500"
            placeholder="提交成功后展示"
          />
        </el-form-item>
        <el-form-item label="页脚">
          <el-input
            v-model="settings.footer_text"
            maxlength="500"
            placeholder="例如：本问卷匿名收集，仅用于统计分析"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <div v-if="!questions.length" class="editor-empty">
      <el-empty description="还没有题目，添加第一道题吧" />
    </div>

    <el-card
      v-for="(question, index) in questions"
      :key="question.clientId"
      shadow="never"
      class="question-card"
    >
      <div class="question-card-header">
        <div class="question-card-left">
          <span class="question-index">第 {{ index + 1 }} 题</span>
          <el-select
            v-model="question.type"
            :disabled="isLocked"
            style="width: 130px"
            @change="onTypeChange(question)"
          >
            <el-option label="单选题" value="single_choice" />
            <el-option label="多选题" value="multiple_choice" />
            <el-option label="填空题" value="text" />
            <el-option label="评分题" value="rating" />
          </el-select>
          <el-switch
            v-model="question.required"
            :disabled="isLocked"
            active-text="必填"
          />
        </div>
        <div class="question-card-actions">
          <el-button
            link
            :disabled="isLocked || index === 0"
            @click="moveQuestion(index, -1)"
          >
            上移
          </el-button>
          <el-button
            link
            :disabled="isLocked || index === questions.length - 1"
            @click="moveQuestion(index, 1)"
          >
            下移
          </el-button>
          <el-button
            link
            type="danger"
            :disabled="isLocked"
            @click="removeQuestion(index)"
          >
            删除
          </el-button>
        </div>
      </div>

      <el-input
        v-model="question.title"
        :disabled="isLocked"
        maxlength="500"
        placeholder="题干"
        class="question-title-input"
      />
      <el-input
        v-model="question.description"
        :disabled="isLocked"
        maxlength="1000"
        placeholder="题目补充说明（选填）"
        class="question-description-input"
      />

      <div
        v-if="
          question.type === 'single_choice' ||
          question.type === 'multiple_choice'
        "
        class="option-editor"
      >
        <div
          v-for="(option, optionIndex) in question.options"
          :key="option.clientId"
          class="option-row"
        >
          <span class="option-index">{{ optionIndex + 1 }}.</span>
          <el-input
            v-model="option.label"
            :disabled="isLocked"
            maxlength="200"
            placeholder="选项文字"
          />
          <el-button
            link
            type="danger"
            :disabled="isLocked"
            @click="removeOption(question, optionIndex)"
          >
            删除
          </el-button>
        </div>
        <el-button
          link
          type="primary"
          :disabled="isLocked"
          @click="addOption(question)"
        >
          + 添加选项
        </el-button>

        <div
          v-if="question.type === 'multiple_choice'"
          class="inline-settings"
        >
          <span>最少选择</span>
          <el-input-number
            v-model="question.settings.min_selected"
            :min="0"
            :max="50"
            :disabled="isLocked"
          />
          <span>最多选择</span>
          <el-input-number
            :model-value="question.settings.max_selected ?? undefined"
            :min="1"
            :max="50"
            :disabled="isLocked"
            placeholder="不限制"
            @update:model-value="
              (value) => (question.settings.max_selected = value ?? null)
            "
          />
        </div>
      </div>

      <div v-else-if="question.type === 'text'" class="inline-settings">
        <span>多行输入</span>
        <el-switch
          v-model="question.settings.multiline"
          :disabled="isLocked"
        />
        <span>最大长度</span>
        <el-input-number
          v-model="question.settings.max_length"
          :min="1"
          :max="5000"
          :disabled="isLocked"
        />
        <el-input
          v-model="question.settings.placeholder"
          :disabled="isLocked"
          maxlength="200"
          placeholder="占位提示"
          style="width: 220px"
        />
      </div>

      <div v-else-if="question.type === 'rating'" class="inline-settings">
        <span>分值上限</span>
        <el-input-number
          v-model="question.settings.max"
          :min="2"
          :max="10"
          :disabled="isLocked"
        />
        <el-input
          v-model="question.settings.min_label"
          :disabled="isLocked"
          maxlength="50"
          placeholder="最低分说明"
          style="width: 180px"
        />
        <el-input
          v-model="question.settings.max_label"
          :disabled="isLocked"
          maxlength="50"
          placeholder="最高分说明"
          style="width: 180px"
        />
      </div>
    </el-card>

    <div class="add-question-row">
      <el-dropdown :disabled="isLocked" @command="addQuestion">
        <el-button type="primary" plain :disabled="isLocked">
          + 添加题目
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="single_choice">单选题</el-dropdown-item>
            <el-dropdown-item command="multiple_choice">多选题</el-dropdown-item>
            <el-dropdown-item command="text">填空题</el-dropdown-item>
            <el-dropdown-item command="rating">评分题</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <el-dialog v-model="previewVisible" title="预览" width="720px">
      <SurveyPreview :survey="previewSurvey" />
    </el-dialog>
  </div>
</template>

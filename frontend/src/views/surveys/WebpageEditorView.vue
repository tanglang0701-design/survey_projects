<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'

import { publicApi } from '@/api/public'
import { surveyApi } from '@/api/surveys'
import StatusTag from '@/components/common/StatusTag.vue'
import HtmlSandboxFrame from '@/components/html/HtmlSandboxFrame.vue'
import { useUnsavedChanges } from '@/composables/useUnsavedChanges'
import { formatBytes } from '@/utils/format'
import { withBaseTarget } from '@/utils/html'
import { byteLength } from '@/utils/validation'
import type { SurveyDetail, SurveySettings } from '@/types'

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
  thank_you_text: '',
  footer_text: '',
})
const html = ref('')
const previewHtml = ref('')
const snapshot = ref('')
const maxHtmlSize = ref(1024 * 1024)

const htmlBytes = computed(() => byteLength(html.value))
const tooLarge = computed(() => htmlBytes.value > maxHtmlSize.value)
const isDirty = computed(
  () => JSON.stringify(toPayload()) !== snapshot.value,
)

let previewTimer: number | undefined

function toPayload() {
  return {
    title: title.value.trim(),
    description: description.value,
    closes_at: closesAt.value
      ? dayjs(closesAt.value).toISOString()
      : null,
    settings: { ...settings },
    html_content: html.value,
  }
}

function markClean() {
  snapshot.value = JSON.stringify(toPayload())
}

async function loadConfig() {
  try {
    const response = await publicApi.config()
    maxHtmlSize.value = response.data.max_html_size
  } catch {
    maxHtmlSize.value = 1024 * 1024
  }
}

async function load() {
  loading.value = true
  try {
    const response = await surveyApi.detail(surveyId)
    const data = response.data
    if (data.type !== 'webpage') {
      router.replace(`/surveys/${surveyId}/edit`)
      return
    }

    detail.value = data
    title.value = data.title
    description.value = data.description
    closesAt.value = data.closes_at
      ? dayjs(data.closes_at).format('YYYY-MM-DDTHH:mm:ss')
      : null
    settings.thank_you_text = data.settings?.thank_you_text ?? ''
    settings.footer_text = data.settings?.footer_text ?? ''
    html.value = data.html_content ?? ''
    previewHtml.value = withBaseTarget(html.value)
    markClean()
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

async function save(showMessage = true): Promise<boolean> {
  if (tooLarge.value) {
    ElMessage.error('网页内容超过大小限制')
    return false
  }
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
  if (!html.value.trim()) {
    ElMessage.warning('网页内容不能为空')
    return
  }
  if (tooLarge.value) {
    ElMessage.error('网页内容超过大小限制')
    return
  }

  try {
    await ElMessageBox.confirm(
      '发布后可通过公开链接访问，确定发布吗？',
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
      '关闭后页面将不可访问，确定关闭吗？',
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

async function copyLink() {
  if (!detail.value) return
  try {
    await navigator.clipboard.writeText(detail.value.public_url)
    ElMessage.success('链接已复制')
  } catch {
    ElMessage.error('复制失败，请手动复制')
  }
}

function openPublic() {
  if (!detail.value) return
  window.open(`${detail.value.public_url}?v=${Date.now()}`, '_blank')
}

watch(html, (value) => {
  window.clearTimeout(previewTimer)
  previewTimer = window.setTimeout(() => {
    previewHtml.value = withBaseTarget(value)
  }, 300)
})

useUnsavedChanges(isDirty)
onMounted(async () => {
  await Promise.all([load(), loadConfig()])
})
</script>

<template>
  <div v-loading="loading" class="page-container editor-page">
    <div class="editor-topbar">
      <el-button link @click="router.push('/surveys')">← 返回</el-button>
      <el-input
        v-model="title"
        class="title-input"
        maxlength="200"
        placeholder="网页标题"
      />
      <StatusTag v-if="detail" :status="detail.status" />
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
      <el-button
        v-if="detail?.status === 'published'"
        @click="copyLink"
      >
        复制链接
      </el-button>
      <el-button
        v-if="detail?.status === 'published'"
        @click="openPublic"
      >
        打开页面
      </el-button>
    </div>

    <el-alert
      v-if="detail?.status === 'published'"
      title="网页已发布：HTML 仍可修改，保存后公开页立即生效"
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
            :rows="2"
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
            placeholder="不设置则不自动关闭"
            clearable
          />
        </el-form-item>
      </el-form>
    </el-card>

    <el-alert
      title="网页会以沙箱方式展示，脚本不能访问平台账号数据。"
      description="图片、样式和链接请使用完整 URL（如 https://www.baidu.com）；相对路径会基于 raw 地址解析，可能返回 404。外部链接默认在新标签页打开。请勿发布钓鱼、欺诈或违规内容。"
      type="warning"
      :closable="false"
      show-icon
      class="editor-alert"
    />

    <div class="webpage-editor-grid">
      <el-card shadow="never" class="webpage-pane">
        <template #header>
          <div class="pane-header">
            <span>HTML 编辑</span>
            <span :class="{ 'size-danger': tooLarge }">
              {{ html.length.toLocaleString() }} 字符 /
              {{ formatBytes(htmlBytes) }} / 上限
              {{ formatBytes(maxHtmlSize) }}
            </span>
          </div>
        </template>
        <el-input
          v-model="html"
          type="textarea"
          :rows="24"
          class="html-editor"
          placeholder="粘贴完整 HTML，例如 <!doctype html><html>...</html>"
        />
      </el-card>

      <el-card shadow="never" class="webpage-pane">
        <template #header>
          <div class="pane-header">
            <span>预览</span>
            <span class="muted">沙箱 iframe</span>
          </div>
        </template>
        <div class="webpage-preview">
          <HtmlSandboxFrame
            :srcdoc="previewHtml"
            title="网页预览"
            height="60vh"
          />
        </div>
      </el-card>
    </div>
  </div>
</template>

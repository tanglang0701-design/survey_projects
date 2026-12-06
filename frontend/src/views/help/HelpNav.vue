<script setup lang="ts">
import { computed } from 'vue'

import type { HelpDoc } from '@/utils/help'

const props = defineProps<{
  docs: HelpDoc[]
  currentSlug: string
  keyword: string
}>()

const emit = defineEmits<{
  'update:keyword': [value: string]
  select: [slug: string]
}>()

const searchKeyword = computed({
  get: () => props.keyword,
  set: (value: string) => emit('update:keyword', value),
})

const audienceLabel: Record<HelpDoc['audience'], string> = {
  all: '通用',
  creator: '创建者',
  respondent: '答题者',
}
</script>

<template>
  <div class="help-nav">
    <el-input
      v-model="searchKeyword"
      placeholder="搜索标题或内容"
      clearable
      class="help-nav-search"
    />

    <p v-if="keyword.trim()" class="help-nav-hint">
      找到 {{ docs.length }} 篇
    </p>

    <nav class="help-nav-list">
      <button
        v-for="doc in docs"
        :key="doc.slug"
        type="button"
        class="help-nav-item"
        :class="{ active: doc.slug === currentSlug }"
        @click="emit('select', doc.slug)"
      >
        <span class="help-nav-title">{{ doc.title }}</span>
        <span class="help-nav-meta">{{ audienceLabel[doc.audience] }}</span>
      </button>

      <p v-if="!docs.length" class="help-nav-empty">没有匹配的内容</p>
    </nav>
  </div>
</template>

<style scoped>
.help-nav {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 14px;
}

.help-nav-search {
  margin-bottom: 10px;
}

.help-nav-hint {
  margin: 0 0 8px;
  color: var(--muted);
  font-size: 12px;
}

.help-nav-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: calc(100vh - 210px);
  overflow-y: auto;
}

.help-nav-item {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 9px 10px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--text);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.help-nav-item:hover {
  background: #f8fafc;
}

.help-nav-item.active {
  background: var(--brand-soft);
  color: var(--brand);
  font-weight: 600;
}

.help-nav-title {
  font-size: 14px;
  line-height: 1.4;
}

.help-nav-meta {
  flex-shrink: 0;
  color: var(--muted);
  font-size: 11px;
  font-weight: 400;
}

.help-nav-empty {
  margin: 12px 4px;
  color: var(--muted);
  font-size: 13px;
}

@media (max-width: 900px) {
  .help-nav-list {
    max-height: none;
  }
}
</style>

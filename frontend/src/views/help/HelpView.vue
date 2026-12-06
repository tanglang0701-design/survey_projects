<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import HelpNav from './HelpNav.vue'
import { getHelpDoc, helpDocs, renderMarkdown } from '@/utils/help'
import type { HelpDoc } from '@/utils/help'

const route = useRoute()
const router = useRouter()

const keyword = ref('')
const tocVisible = ref(false)

const audienceLabel: Record<HelpDoc['audience'], string> = {
  all: '通用',
  creator: '创建者',
  respondent: '答题者',
}

const currentDoc = computed(() =>
  getHelpDoc(String(route.params.slug || '')),
)

const filteredDocs = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return helpDocs
  return helpDocs.filter((doc) => doc.searchText.includes(query))
})

const currentIndex = computed(() =>
  helpDocs.findIndex((doc) => doc.slug === currentDoc.value?.slug),
)

const previousDoc = computed(() =>
  currentIndex.value > 0 ? helpDocs[currentIndex.value - 1] : null,
)

const nextDoc = computed(() => {
  if (currentIndex.value < 0 || currentIndex.value >= helpDocs.length - 1) {
    return null
  }
  return helpDocs[currentIndex.value + 1]
})

const articleHtml = computed(() =>
  renderMarkdown(currentDoc.value?.content || ''),
)

function openDoc(slug: string) {
  router.push(`/help/${slug}`)
  tocVisible.value = false
}

// 帮助正文里的站内链接交给路由处理，避免整页刷新。
function handleArticleClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null
  const link = target?.closest('a')
  if (!link) return
  const href = link.getAttribute('href') || ''
  if (href.startsWith('/help')) {
    event.preventDefault()
    router.push(href)
  }
}

watch(
  () => route.params.slug,
  () => window.scrollTo({ top: 0 }),
)
</script>

<template>
  <div class="page-container help-page">
    <div class="page-heading help-heading">
      <div>
        <h1>帮助中心</h1>
        <p class="page-subtitle">图文操作说明，按目录或关键词查找</p>
      </div>
      <el-button class="help-toc-toggle" @click="tocVisible = true">
        目录
      </el-button>
    </div>

    <div class="help-layout">
      <aside class="help-sidebar">
        <HelpNav
          :docs="filteredDocs"
          :current-slug="currentDoc?.slug || ''"
          :keyword="keyword"
          @update:keyword="keyword = $event"
          @select="openDoc"
        />
      </aside>

      <article v-if="currentDoc" class="help-article">
        <header class="help-article-header">
          <h2>{{ currentDoc.title }}</h2>
          <p v-if="currentDoc.summary" class="help-article-summary">
            {{ currentDoc.summary }}
          </p>
          <div class="help-article-meta">
            <span>{{ audienceLabel[currentDoc.audience] }}</span>
            <span v-if="currentDoc.updated">更新于 {{ currentDoc.updated }}</span>
          </div>
        </header>

        <div
          class="help-content"
          @click="handleArticleClick"
          v-html="articleHtml"
        />

        <footer class="help-pager">
          <el-button v-if="previousDoc" text @click="openDoc(previousDoc.slug)">
            ← {{ previousDoc.title }}
          </el-button>
          <span v-else />
          <el-button v-if="nextDoc" text @click="openDoc(nextDoc.slug)">
            {{ nextDoc.title }} →
          </el-button>
        </footer>
      </article>

      <el-empty v-else description="帮助内容不存在" />
    </div>

    <el-drawer
      v-model="tocVisible"
      title="帮助目录"
      direction="ltr"
      size="82%"
    >
      <HelpNav
        :docs="filteredDocs"
        :current-slug="currentDoc?.slug || ''"
        :keyword="keyword"
        @update:keyword="keyword = $event"
        @select="openDoc"
      />
    </el-drawer>
  </div>
</template>

<style scoped>
.help-layout {
  display: grid;
  grid-template-columns: 250px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.help-sidebar {
  position: sticky;
  top: 84px;
}

.help-article {
  min-width: 0;
  padding: 32px 38px 24px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 16px;
}

.help-article-header {
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border);
}

.help-article-header h2 {
  margin: 0;
  font-size: 26px;
  letter-spacing: -0.02em;
}

.help-article-summary {
  margin: 8px 0 0;
  color: var(--muted);
  font-size: 14px;
}

.help-article-meta {
  display: flex;
  gap: 16px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 12px;
}

.help-content {
  max-width: 820px;
  padding-top: 8px;
  color: var(--text);
  font-size: 15px;
  line-height: 1.8;
}

.help-content :deep(h2) {
  margin: 30px 0 10px;
  font-size: 20px;
  letter-spacing: -0.01em;
}

.help-content :deep(h3) {
  margin: 22px 0 8px;
  font-size: 16px;
}

.help-content :deep(p) {
  margin: 10px 0;
}

.help-content :deep(ul),
.help-content :deep(ol) {
  margin: 10px 0;
  padding-left: 24px;
}

.help-content :deep(li) {
  margin: 4px 0;
}

.help-content :deep(a) {
  color: var(--brand);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.help-content :deep(table) {
  width: 100%;
  margin: 14px 0;
  border-collapse: collapse;
  font-size: 14px;
}

.help-content :deep(th),
.help-content :deep(td) {
  padding: 8px 12px;
  border: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
  line-height: 1.6;
}

.help-content :deep(th) {
  background: #f8fafc;
  font-weight: 600;
}

.help-content :deep(code) {
  padding: 2px 6px;
  border-radius: 4px;
  background: #f1f5f9;
  font-size: 13px;
}

.help-content :deep(pre) {
  margin: 14px 0;
  padding: 14px 16px;
  overflow-x: auto;
  border-radius: 10px;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 13px;
  line-height: 1.6;
}

.help-content :deep(pre code) {
  padding: 0;
  background: transparent;
  color: inherit;
}

.help-content :deep(blockquote) {
  margin: 12px 0;
  padding: 8px 14px;
  border-left: 3px solid var(--brand);
  background: var(--brand-soft);
  color: var(--muted);
}

.help-content :deep(.help-image) {
  display: block;
  max-width: 100%;
  margin: 18px auto 6px;
  border: 1px solid var(--border);
  border-radius: 10px;
}

.help-content :deep(em) {
  color: var(--muted);
  font-style: normal;
  font-size: 13px;
}

.help-pager {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 32px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.help-toc-toggle {
  display: none;
}

@media (max-width: 900px) {
  .help-layout {
    grid-template-columns: 1fr;
  }

  .help-sidebar {
    display: none;
  }

  .help-toc-toggle {
    display: inline-flex;
  }

  .help-article {
    padding: 20px 18px;
    border-radius: 12px;
  }

  .help-article-header h2 {
    font-size: 22px;
  }
}
</style>

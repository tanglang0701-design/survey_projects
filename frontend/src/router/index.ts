import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import AgentEntryView from '@/views/agent/AgentEntryView.vue'
import AiPointsView from '@/views/ai-points/AiPointsView.vue'
import LoginView from '@/views/auth/LoginView.vue'
import HelpView from '@/views/help/HelpView.vue'
import RegisterView from '@/views/auth/RegisterView.vue'
import NotFoundView from '@/views/NotFoundView.vue'
import PublicEntryView from '@/views/public/PublicEntryView.vue'
import SurveyCreateView from '@/views/surveys/SurveyCreateView.vue'
import SurveyEditorView from '@/views/surveys/SurveyEditorView.vue'
import SurveyListView from '@/views/surveys/SurveyListView.vue'
import SurveyStatsView from '@/views/surveys/SurveyStatsView.vue'
import TokensView from '@/views/tokens/TokensView.vue'
import WebpageEditorView from '@/views/surveys/WebpageEditorView.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/surveys',
  },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { guestOnly: true, bare: true },
  },
  {
    path: '/register',
    name: 'register',
    component: RegisterView,
    meta: { guestOnly: true, bare: true },
  },
  {
    path: '/surveys',
    name: 'survey-list',
    component: SurveyListView,
    meta: { requiresAuth: true },
  },
  {
    path: '/agent-entry',
    name: 'agent-entry',
    component: AgentEntryView,
    meta: { requiresAuth: true },
  },
  {
    path: '/ai-points',
    name: 'ai-points',
    component: AiPointsView,
    meta: { requiresAuth: true },
  },
  {
    path: '/tokens',
    name: 'tokens',
    component: TokensView,
    meta: { requiresAuth: true },
  },
  {
    path: '/help',
    name: 'help',
    component: HelpView,
  },
  {
    path: '/help/:slug',
    name: 'help-detail',
    component: HelpView,
  },
  {
    path: '/surveys/new',
    name: 'survey-create',
    component: SurveyCreateView,
    meta: { requiresAuth: true },
  },
  {
    path: '/surveys/:id/edit',
    name: 'survey-edit',
    component: SurveyEditorView,
    meta: { requiresAuth: true },
  },
  {
    path: '/surveys/:id/webpage',
    name: 'webpage-edit',
    component: WebpageEditorView,
    meta: { requiresAuth: true },
  },
  {
    path: '/surveys/:id/stats',
    name: 'survey-stats',
    component: SurveyStatsView,
    meta: { requiresAuth: true },
  },
  {
    path: '/s/:slug',
    name: 'public-entry',
    component: PublicEntryView,
    meta: { bare: true },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: NotFoundView,
    meta: { bare: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.token) {
    return '/surveys'
  }
})

export default router

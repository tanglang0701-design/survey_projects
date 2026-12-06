<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'

import AppHeader from '@/components/layout/AppHeader.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const bare = computed(() => Boolean(route.meta.bare))

onMounted(() => {
  auth.init()
})
</script>

<template>
  <AppHeader v-if="!bare" />
  <router-view />
</template>

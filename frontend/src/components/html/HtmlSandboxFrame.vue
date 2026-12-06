<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  src?: string
  srcdoc?: string
  title?: string
  height?: string
}>()

const style = computed(() => ({
  width: '100%',
  height: props.height || '100%',
  border: '0',
  background: '#fff',
}))
</script>

<template>
  <iframe
    :src="src"
    :srcdoc="srcdoc"
    :title="title || '网页内容'"
    sandbox="allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox"
    referrerpolicy="no-referrer"
    :style="style"
  />
</template>

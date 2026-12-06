<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps<{
  distribution: Array<{ value: number; count: number }>
  average: number
}>()

const el = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let observer: ResizeObserver | null = null

function render() {
  if (!chart) return
  const items = [...props.distribution].sort((a, b) => a.value - b.value)
  chart.setOption(
    {
      grid: { left: 45, right: 25, top: 20, bottom: 35 },
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: items.map((item) => `${item.value}分`),
      },
      yAxis: { type: 'value', minInterval: 1 },
      series: [
        {
          type: 'bar',
          barMaxWidth: 42,
          data: items.map((item) => item.count),
          itemStyle: { borderRadius: [4, 4, 0, 0] },
          label: { show: true, position: 'top' },
        },
      ],
    },
    true,
  )
}

onMounted(() => {
  if (!el.value) return
  chart = echarts.init(el.value)
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(el.value)
  render()
})

watch(() => props.distribution, render, { deep: true })

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div>
    <div class="rating-average">平均分：{{ props.average }}</div>
    <div ref="el" class="chart-canvas" style="height: 220px" />
  </div>
</template>

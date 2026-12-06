<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

import type { ChoiceStatOption } from '@/types'

const props = defineProps<{
  options: ChoiceStatOption[]
  multiple?: boolean
}>()

const el = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let observer: ResizeObserver | null = null

const chartHeight = computed(() =>
  Math.max(200, props.options.length * 42 + 40),
)

function render() {
  if (!chart) return
  const items = [...props.options].reverse()
  chart.setOption(
    {
      grid: { left: 110, right: 70, top: 10, bottom: 20 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      xAxis: { type: 'value', minInterval: 1 },
      yAxis: {
        type: 'category',
        data: items.map((item) => item.label),
        axisTick: { show: false },
      },
      series: [
        {
          type: 'bar',
          barMaxWidth: 22,
          data: items.map((item) => ({
            value: item.count,
            label: {
              show: true,
              position: 'right',
              formatter: `${item.count} (${item.percent}%)`,
            },
          })),
          itemStyle: { borderRadius: [0, 4, 4, 0] },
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

watch(() => props.options, render, { deep: true })

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div>
    <div ref="el" :style="{ height: chartHeight + 'px' }" class="chart-canvas" />
    <div v-if="multiple" class="chart-note">
      多选题百分比 = 选择人数 / 该题作答人数，合计可能超过 100%
    </div>
  </div>
</template>

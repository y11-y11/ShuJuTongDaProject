<template>
  <div class="dashboard">
    <div v-if="loading" class="da-loading">加载中…</div>
    <template v-else>
      <div class="stats">
        <div class="stat-card da-card">
          <span class="stat-label">总查询数</span>
          <span class="da-stat-value">{{ stats.total }}</span>
        </div>
        <div class="stat-card da-card">
          <span class="stat-label">执行成功率</span>
          <span class="da-stat-value">{{ stats.successRate }}%</span>
        </div>
        <div class="stat-card da-card">
          <span class="stat-label">平均耗时</span>
          <span class="da-stat-value">{{ stats.avgDuration }}<small>ms</small></span>
        </div>
        <div class="stat-card da-card">
          <span class="stat-label">失败数</span>
          <span class="da-stat-value" style="color: var(--da-danger)">{{ stats.failed }}</span>
        </div>
      </div>

      <div class="charts">
        <div class="da-card chart-panel">
          <h3 class="chart-title">查询状态分布</h3>
          <BaseChart v-if="stats.total" :option="statusOption" height="280px" />
          <div v-else class="da-empty">暂无数据</div>
        </div>
        <div class="da-card chart-panel">
          <h3 class="chart-title">每日查询趋势</h3>
          <BaseChart v-if="daily.length" :option="dailyOption" height="280px" />
          <div v-else class="da-empty">暂无数据</div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import BaseChart from '@/components/BaseChart.vue'
import { listHistory } from '@/api'

const loading = ref(true)
const total = ref(0)
const success = ref(0)
const failed = ref(0)
const avgDuration = ref(0)
const daily = ref<{ date: string; count: number }[]>([])

const stats = computed(() => ({
  total: total.value,
  successRate: total.value ? Math.round((success.value / total.value) * 1000) / 10 : 0,
  avgDuration: avgDuration.value,
  failed: failed.value,
}))

const statusOption = computed<echarts.EChartsOption>(() => ({
  tooltip: { trigger: 'item' },
  legend: { bottom: 0 },
  series: [{
    type: 'pie',
    radius: ['45%', '70%'],
    label: { show: false },
    data: [
      { name: '成功', value: success.value, itemStyle: { color: '#0ca30c' } },
      { name: '失败', value: failed.value, itemStyle: { color: '#d03b3b' } },
    ],
  }],
}))

const dailyOption = computed<echarts.EChartsOption>(() => ({
  tooltip: { trigger: 'axis' },
  grid: { left: 8, right: 8, top: 24, bottom: 8, containLabel: true },
  xAxis: { type: 'category', data: daily.value.map((d) => d.date) },
  yAxis: { type: 'value', minInterval: 1 },
  series: [{ type: 'line', smooth: true, data: daily.value.map((d) => d.count), itemStyle: { color: '#2a78d6' }, areaStyle: { color: '#cde2fb' } }],
}))

onMounted(async () => {
  try {
    const data = await listHistory(1, 100)
    total.value = data.total
    const items = data.items
    success.value = items.filter((i) => i.status === 'success').length
    failed.value = items.filter((i) => i.status === 'failed').length
    const withDur = items.filter((i) => i.duration_ms != null)
    avgDuration.value = withDur.length ? Math.round(withDur.reduce((s, i) => s + (i.duration_ms || 0), 0) / withDur.length) : 0

    const byDay = new Map<string, number>()
    for (const i of items) {
      const d = i.created_at ? i.created_at.slice(0, 10) : 'unknown'
      byDay.set(d, (byDay.get(d) || 0) + 1)
    }
    daily.value = [...byDay.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([date, count]) => ({ date, count }))
  } catch (e) {
    /* 忽略加载错误，显示空状态 */
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-lg);
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--da-space);
}
.stat-card {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-xs);
  padding: var(--da-space-lg);
}
.stat-label {
  font-size: var(--da-font-sm);
  color: var(--da-text-secondary);
}
.stat-card small {
  font-size: var(--da-font-sm);
  color: var(--da-text-muted);
}
.charts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--da-space);
}
.chart-panel {
  padding: var(--da-space);
}
.chart-title {
  margin: 0 0 var(--da-space);
  font-size: var(--da-font-base);
}
</style>

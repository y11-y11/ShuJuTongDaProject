<template>
  <div class="eval">
    <div class="eval__head">
      <h3>评测集（{{ cases.length }} 题）</h3>
      <span>
        <el-button @click="addVisible = true">添加样本</el-button>
        <el-button type="primary" :loading="running" @click="run">运行评测</el-button>
      </span>
    </div>

    <el-table v-loading="loading" :data="cases" border>
      <el-table-column prop="query_text" label="问题" show-overflow-tooltip min-width="200" />
      <el-table-column prop="expected_sql" label="标准 SQL" show-overflow-tooltip min-width="240" />
      <el-table-column label="操作" width="80" fixed="right">
        <template #default="{ row }">
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div v-if="result" class="da-card eval__result">
      <h3 class="eval__result-title">评测结果（{{ result.total }} 题）</h3>
      <div class="eval__metrics">
        <div class="metric">
          <span class="metric-label">准确率</span>
          <span class="da-stat-value">{{ pct(result.metrics.accuracy) }}</span>
        </div>
        <div class="metric">
          <span class="metric-label">召回命中率</span>
          <span class="da-stat-value">{{ pct(result.metrics.recall_hit_rate) }}</span>
        </div>
        <div class="metric">
          <span class="metric-label">执行成功率</span>
          <span class="da-stat-value">{{ pct(result.metrics.execution_success_rate) }}</span>
        </div>
        <div class="metric">
          <span class="metric-label">平均耗时</span>
          <span class="da-stat-value">{{ Math.round(result.metrics.avg_duration_ms) }}<small>ms</small></span>
        </div>
      </div>

      <BaseChart :option="metricsOption" height="260px" />

      <el-table :data="result.details" size="small" border>
        <el-table-column prop="query" label="问题" show-overflow-tooltip min-width="180" />
        <el-table-column label="准确" width="70">
          <template #default="{ row }">{{ row.accurate ? '✓' : '✗' }}</template>
        </el-table-column>
        <el-table-column label="召回命中" width="90">
          <template #default="{ row }">{{ Math.round(row.recall_hit * 100) }}%</template>
        </el-table-column>
        <el-table-column label="耗时" width="90">
          <template #default="{ row }">{{ row.duration_ms }}ms</template>
        </el-table-column>
        <el-table-column prop="error" label="错误" show-overflow-tooltip min-width="140" />
      </el-table>
    </div>

    <el-dialog v-model="addVisible" title="添加评测样本" width="560px">
      <el-form label-width="80px">
        <el-form-item label="问题">
          <el-input v-model="form.query_text" type="textarea" :rows="2" placeholder="例如：2025年总销售额" />
        </el-form-item>
        <el-form-item label="标准 SQL">
          <el-input v-model="form.expected_sql" type="textarea" :rows="3" placeholder="标准答案 SQL" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addVisible = false">取消</el-button>
        <el-button type="primary" @click="addCase">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import BaseChart from '@/components/BaseChart.vue'
import { addEvalCase, deleteEvalCase, listEvalCases, runEval } from '@/api'
import type { EvalCase, EvalResult } from '@/types'

const cases = ref<EvalCase[]>([])
const loading = ref(false)
const running = ref(false)
const result = ref<EvalResult | null>(null)
const addVisible = ref(false)
const form = reactive({ query_text: '', expected_sql: '' })

const metricsOption = computed<echarts.EChartsOption>(() => {
  const m = result.value!.metrics
  return {
    tooltip: { trigger: 'axis', valueFormatter: (v) => `${Number(v) * 100}%` },
    grid: { left: 8, right: 8, top: 24, bottom: 8, containLabel: true },
    xAxis: { type: 'category', data: ['准确率', '召回命中率', '执行成功率'] },
    yAxis: { type: 'value', max: 1 },
    series: [{
      type: 'bar',
      data: [m.accuracy, m.recall_hit_rate, m.execution_success_rate],
      itemStyle: { color: '#2a78d6', borderRadius: [4, 4, 0, 0] },
    }],
  }
})

function pct(v: number) {
  return `${Math.round(v * 1000) / 10}%`
}

async function load() {
  loading.value = true
  try {
    cases.value = (await listEvalCases(1, 100)).items
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    loading.value = false
  }
}

async function addCase() {
  if (!form.query_text.trim()) return
  try {
    await addEvalCase({ query_text: form.query_text, expected_sql: form.expected_sql || undefined })
    ElMessage.success('已添加')
    addVisible.value = false
    form.query_text = ''
    form.expected_sql = ''
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

async function remove(row: EvalCase) {
  await ElMessageBox.confirm('确定删除该评测样本？', '提示', { type: 'warning' })
  try {
    await deleteEvalCase(row.id)
    ElMessage.success('已删除')
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

async function run() {
  running.value = true
  try {
    result.value = await runEval()
    ElMessage.success('评测完成')
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    running.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.eval {
  display: flex;
  flex-direction: column;
  gap: var(--da-space);
}
.eval__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.eval__head h3 {
  margin: 0;
}
.eval__result {
  padding: var(--da-space);
  display: flex;
  flex-direction: column;
  gap: var(--da-space);
}
.eval__result-title {
  margin: 0;
}
.eval__metrics {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--da-space);
}
.metric {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-xs);
  padding: var(--da-space);
  background: var(--da-page);
  border-radius: var(--da-radius);
}
.metric-label {
  font-size: var(--da-font-sm);
  color: var(--da-text-secondary);
}
.metric small {
  font-size: var(--da-font-sm);
  color: var(--da-text-muted);
}
</style>

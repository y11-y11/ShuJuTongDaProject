<template>
  <div class="history">
    <div class="history__filters">
      <el-select v-model="status" placeholder="全部状态" clearable style="width: 140px">
        <el-option label="成功" value="success" />
        <el-option label="失败" value="failed" />
      </el-select>
      <el-input v-model="keyword" placeholder="按问题关键词筛选" clearable style="width: 240px" @keyup.enter="load" />
      <el-button type="primary" @click="load">查询</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border>
      <el-table-column prop="query_text" label="问题" show-overflow-tooltip min-width="240" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'success' ? 'success' : 'danger'">{{ row.status === 'success' ? '成功' : '失败' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="耗时" width="100">
        <template #default="{ row }">{{ row.duration_ms != null ? row.duration_ms + 'ms' : '-' }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" width="180">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="showDetail(row)">详情</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="history__pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next, total"
        @current-change="load"
      />
    </div>

    <el-dialog v-model="detailVisible" title="查询详情" width="720px">
      <template v-if="detail">
        <div class="detail-row"><span class="detail-label">问题</span>{{ detail.query_text }}</div>
        <div class="detail-row"><span class="detail-label">状态</span>{{ detail.status }}（{{ detail.duration_ms ?? '-' }}ms）</div>
        <div v-if="detail.generated_sql" class="detail-row">
          <span class="detail-label">SQL</span>
          <pre class="sql-block">{{ detail.generated_sql }}</pre>
        </div>
        <div v-if="detail.explain_text" class="detail-row">
          <span class="detail-label">解读</span>{{ detail.explain_text }}
        </div>
        <div v-if="detail.result_preview" class="detail-row">
          <span class="detail-label">结果预览</span>
          <el-table :data="detail.result_preview.rows" size="small" border>
            <el-table-column v-for="c in detail.result_preview.columns" :key="String(c)" :prop="String(c)" :label="String(c)" />
          </el-table>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deleteHistory, listHistory } from '@/api'
import type { QueryHistory } from '@/types'

const items = ref<QueryHistory[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const status = ref('')
const keyword = ref('')
const loading = ref(false)
const detailVisible = ref(false)
const detail = ref<QueryHistory | null>(null)

async function load() {
  loading.value = true
  try {
    const data = await listHistory(page.value, pageSize, status.value || undefined, keyword.value || undefined)
    items.value = data.items
    total.value = data.total
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    loading.value = false
  }
}

function showDetail(row: QueryHistory) {
  detail.value = row
  detailVisible.value = true
}

async function remove(row: QueryHistory) {
  await ElMessageBox.confirm('确定删除这条历史记录？', '提示', { type: 'warning' })
  try {
    await deleteHistory(row.id)
    ElMessage.success('已删除')
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

function formatTime(s: string) {
  return s ? new Date(s).toLocaleString() : '-'
}

onMounted(load)
</script>

<style scoped>
.history {
  display: flex;
  flex-direction: column;
  gap: var(--da-space);
}
.history__filters {
  display: flex;
  gap: var(--da-space-sm);
}
.history__pager {
  display: flex;
  justify-content: flex-end;
}
.detail-row {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-xs);
  margin-bottom: var(--da-space);
}
.detail-label {
  font-size: var(--da-font-sm);
  font-weight: 600;
  color: var(--da-text-secondary);
}
.sql-block {
  margin: 0;
  padding: var(--da-space-sm);
  background: #f5f5f4;
  border-radius: var(--da-radius);
  font-size: var(--da-font-xs);
  white-space: pre-wrap;
  word-break: break-all;
}
</style>

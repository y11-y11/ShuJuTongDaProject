<template>
  <div class="chat">
    <aside class="chat__sessions">
      <div class="chat__sessions-head">
        <el-button type="primary" size="small" @click="newSession">＋ 新建会话</el-button>
      </div>
      <div class="chat__sessions-list">
        <div
          v-for="c in sessions"
          :key="c.id"
          class="session-item"
          :class="{ active: c.id === currentId }"
          @click="selectSession(c.id)"
        >
          <span class="session-item__title">{{ c.title || '未命名会话' }}</span>
          <el-icon class="session-item__del" @click.stop="removeSession(c)"><Delete /></el-icon>
        </div>
        <div v-if="!sessions.length" class="da-empty">暂无会话，点击「新建会话」开始</div>
      </div>
    </aside>

    <main class="chat__main">
      <div class="chat__messages">
        <div v-if="!turns.length" class="da-empty" style="height: 100%">
          <p style="font-size: var(--da-font-lg)">向数据通达提问</p>
          <p style="margin: 0">例如：去年华东区销售额前三的省份</p>
        </div>

        <div v-for="(t, i) in turns" :key="i" class="turn">
          <div class="turn__q">{{ t.question }}</div>
          <div class="turn__a">
            <div v-if="t.status === 'running'" class="turn__progress">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>正在处理{{ t.progress ? '：' + t.progress : '' }}</span>
            </div>

            <el-alert v-if="t.error" :title="t.error" type="error" :closable="false" show-icon />

            <template v-if="t.sql">
              <div class="turn__label">SQL</div>
              <pre class="sql-block">{{ t.sql }}</pre>
            </template>

            <template v-if="t.columns.length">
              <div class="turn__toolbar">
                <span class="turn__label">查询结果</span>
                <span>
                  <el-button-group>
                    <el-button size="small" :type="t.view === 'table' ? 'primary' : 'default'" @click="t.view = 'table'">表格</el-button>
                    <el-button v-if="t.viz.chart_type" size="small" :type="t.view === 'chart' ? 'primary' : 'default'" @click="t.view = 'chart'">图表</el-button>
                  </el-button-group>
                  <el-button size="small" @click="exportCsv(t)">导出 CSV</el-button>
                </span>
              </div>

              <el-table v-if="t.view === 'table' || !t.viz.chart_type" :data="t.rows" size="small" border>
                <el-table-column v-for="c in t.columns" :key="c" :prop="String(c)" :label="String(c)" />
              </el-table>
              <BaseChart v-else :option="chartOption(t)" height="320px" />
            </template>

            <div v-if="t.explain" class="turn__explain">
              <span class="turn__label">解读</span>
              <span>{{ t.explain }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="chat__input">
        <el-input
          v-model="draft"
          type="textarea"
          :rows="2"
          resize="none"
          placeholder="输入问题，Enter 发送，Shift+Enter 换行"
          @keydown.enter.exact.prevent="send"
        />
        <el-button type="primary" :loading="sending" @click="send">发送</el-button>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Delete, Loading } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import BaseChart from '@/components/BaseChart.vue'
import { createConversation, deleteConversation, listConversations } from '@/api'
import { streamQuery } from '@/api/http'
import type { Conversation, SseEvent } from '@/types'

interface Turn {
  question: string
  sql: string
  columns: string[]
  rows: unknown[][]
  explain: string
  viz: { chart_type: string | null; reason: string }
  error: string | null
  status: 'running' | 'done' | 'error'
  progress: string
  view: 'table' | 'chart'
}

const sessions = ref<Conversation[]>([])
const currentId = ref<string | null>(null)
const turnsBySession = reactive<Record<string, Turn[]>>({})
const turns = computed(() => (currentId.value ? turnsBySession[currentId.value] || [] : []))
const draft = ref('')
const sending = ref(false)

onMounted(async () => {
  try {
    sessions.value = (await listConversations()).items
    if (sessions.value.length) {
      currentId.value = sessions.value[0].id
    } else {
      await newSession()
    }
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
})

async function newSession() {
  try {
    const c = await createConversation()
    sessions.value.unshift(c)
    currentId.value = c.id
    turnsBySession[c.id] = []
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

function selectSession(id: string) {
  currentId.value = id
  if (!turnsBySession[id]) turnsBySession[id] = []
}

async function removeSession(c: Conversation) {
  try {
    await deleteConversation(c.id)
    sessions.value = sessions.value.filter((s) => s.id !== c.id)
    delete turnsBySession[c.id]
    if (currentId.value === c.id) currentId.value = sessions.value[0]?.id || null
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

async function send() {
  const q = draft.value.trim()
  if (!q || sending.value || !currentId.value) return
  draft.value = ''
  const sid = currentId.value
  if (!turnsBySession[sid]) turnsBySession[sid] = []

  const turn: Turn = {
    question: q, sql: '', columns: [], rows: [], explain: '',
    viz: { chart_type: null, reason: '' }, error: null, status: 'running', progress: '', view: 'table',
  }
  turnsBySession[sid].push(turn)
  sending.value = true
  try {
    await streamQuery(q, sid, (ev) => {
      const e = ev as unknown as SseEvent
      if (e.type === 'progress') turn.progress = e.step || ''
      else if (e.type === 'sql') turn.sql = e.sql || ''
      else if (e.type === 'explain') turn.explain = e.text || ''
      else if (e.type === 'viz') turn.viz = { chart_type: e.chart_type ?? null, reason: e.reason || '' }
      else if (e.type === 'result') { turn.columns = e.data?.columns || []; turn.rows = e.data?.rows || [] }
      else if (e.type === 'error') turn.error = e.message || '查询失败'
    })
    turn.status = turn.error ? 'error' : 'done'
  } catch (e) {
    turn.error = (e as Error).message
    turn.status = 'error'
  } finally {
    sending.value = false
  }
}

function chartOption(t: Turn): echarts.EChartsOption {
  const names = t.rows.map((r) => String(r[0]))
  const values = t.rows.map((r) => Number(r[1]))
  if (t.viz.chart_type === 'pie') {
    return {
      tooltip: { trigger: 'item' },
      series: [{ type: 'pie', radius: ['40%', '70%'], data: names.map((n, i) => ({ name: n, value: values[i] })) }],
    }
  }
  const seriesType = t.viz.chart_type === 'line' ? 'line' : 'bar'
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: 8, right: 8, top: 24, bottom: 8, containLabel: true },
    xAxis: { type: 'category', data: names },
    yAxis: { type: 'value' },
    series: [{ type: seriesType, data: values, itemStyle: { color: '#2a78d6' } }],
  }
}

function exportCsv(t: Turn) {
  const header = t.columns.map(String).join(',')
  const lines = t.rows.map((row) =>
    row.map((cell) => {
      const s = String(cell ?? '')
      return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
    }).join(','),
  )
  const blob = new Blob(['﻿' + [header, ...lines].join('\n')], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'query-result.csv'
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.chat {
  display: flex;
  height: 100%;
  gap: var(--da-space);
}
.chat__sessions {
  width: 220px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: var(--da-space-sm);
}
.chat__sessions-head {
  padding: var(--da-space-sm);
}
.chat__sessions-list {
  flex: 1;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: var(--da-space-xs);
}
.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--da-space-sm) var(--da-space);
  border-radius: var(--da-radius);
  cursor: pointer;
  font-size: var(--da-font-sm);
}
.session-item:hover {
  background: var(--da-primary-bg);
}
.session-item.active {
  background: var(--da-primary-light);
}
.session-item__title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-item__del {
  color: var(--da-text-muted);
}
.chat__main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--da-surface);
  border: 1px solid var(--da-border);
  border-radius: var(--da-radius-lg);
  overflow: hidden;
}
.chat__messages {
  flex: 1;
  overflow: auto;
  padding: var(--da-space-lg);
  display: flex;
  flex-direction: column;
  gap: var(--da-space-lg);
}
.turn {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-sm);
}
.turn__q {
  align-self: flex-end;
  max-width: 70%;
  padding: var(--da-space-sm) var(--da-space);
  background: var(--da-primary);
  color: #fff;
  border-radius: var(--da-radius-lg) var(--da-radius-lg) var(--da-radius-sm) var(--da-radius-lg);
}
.turn__a {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-sm);
}
.turn__progress {
  display: flex;
  align-items: center;
  gap: var(--da-space-sm);
  color: var(--da-text-secondary);
  font-size: var(--da-font-sm);
}
.turn__label {
  font-size: var(--da-font-sm);
  font-weight: 600;
  color: var(--da-text-secondary);
}
.sql-block {
  margin: 0;
  padding: var(--da-space);
  background: #f5f5f4;
  border-radius: var(--da-radius);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: var(--da-font-sm);
  white-space: pre-wrap;
  word-break: break-all;
}
.turn__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--da-space-sm);
}
.turn__explain {
  display: flex;
  flex-direction: column;
  gap: var(--da-space-xs);
  padding: var(--da-space-sm) var(--da-space);
  background: var(--da-primary-bg);
  border-radius: var(--da-radius);
  font-size: var(--da-font-sm);
  color: var(--da-text-secondary);
}
.chat__input {
  display: flex;
  gap: var(--da-space-sm);
  padding: var(--da-space);
  border-top: 1px solid var(--da-border);
}
</style>

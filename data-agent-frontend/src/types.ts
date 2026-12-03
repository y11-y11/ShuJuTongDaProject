// 数据通达前端类型定义

export type Role = 'viewer' | 'analyst' | 'admin'

export interface User {
  id: string
  username: string
  role: Role
  display_name: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface LoginResult {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface Conversation {
  id: string
  title: string | null
  created_at: string
  updated_at: string
}

export interface QueryHistory {
  id: string
  session_id: string | null
  query_text: string | null
  generated_sql: string | null
  result_preview: { columns: string[]; rows: unknown[][] } | null
  explain_text: string | null
  status: string | null
  duration_ms: number | null
  created_at: string
}

export interface EvalCase {
  id: string
  query_text: string
  expected_sql: string | null
  expected_result: Record<string, unknown> | null
  created_at: string
}

export interface Permission {
  id: string
  role: string
  resource_type: 'table' | 'column'
  resource_id: string
  resource_name: string | null
  created_at: string
}

export interface EvalMetrics {
  accuracy: number
  recall_hit_rate: number
  execution_success_rate: number
  avg_duration_ms: number
}

export interface EvalDetail {
  case_id: string
  query: string
  exec_success: boolean
  accurate: boolean
  recall_hit: number
  duration_ms: number
  generated_sql: string | null
  error: string | null
}

export interface EvalResult {
  metrics: EvalMetrics
  total: number
  details: EvalDetail[]
}

export interface Paged<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

// SSE 事件
export interface SseEvent {
  type: 'progress' | 'sql' | 'result' | 'explain' | 'viz' | 'error'
  step?: string
  sql?: string
  text?: string
  chart_type?: string | null
  reason?: string
  message?: string
  data?: { columns: string[]; rows: unknown[][] }
}

// 后端 API 封装
import { request } from './http'
import { useAuthStore } from '@/stores/auth'
import type {
  Conversation, EvalCase, EvalResult, LoginResult, Paged, Permission, QueryHistory, User,
} from '@/types'

// ---- 认证 ----
export async function login(username: string, password: string): Promise<LoginResult> {
  const data = await request<LoginResult>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
  const auth = useAuthStore()
  auth.setToken(data.access_token, data.refresh_token)
  auth.setUser(data.user)
  return data
}

export async function fetchMe(): Promise<User> {
  const data = await request<User>('/auth/me')
  useAuthStore().setUser(data)
  return data
}

// ---- 会话 ----
export const listConversations = (page = 1, pageSize = 50) =>
  request<Paged<Conversation>>(`/conversations?page=${page}&page_size=${pageSize}`)

export const createConversation = (title?: string) =>
  request<Conversation>('/conversations', { method: 'POST', body: JSON.stringify({ title }) })

export const deleteConversation = (id: string) =>
  request<null>(`/conversations/${id}`, { method: 'DELETE' })

// ---- 历史 ----
export const listHistory = (page = 1, pageSize = 20, status?: string, keyword?: string) => {
  const q = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
  if (status) q.set('status', status)
  if (keyword) q.set('keyword', keyword)
  return request<Paged<QueryHistory>>(`/history?${q.toString()}`)
}

export const getHistory = (id: string) => request<QueryHistory>(`/history/${id}`)
export const deleteHistory = (id: string) => request<null>(`/history/${id}`, { method: 'DELETE' })

// ---- 用户管理（admin）----
export const listUsers = (page = 1, pageSize = 20, keyword?: string) => {
  const q = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
  if (keyword) q.set('keyword', keyword)
  return request<Paged<User>>(`/admin/users?${q.toString()}`)
}

export const createUser = (payload: { username: string; password: string; role: string; display_name?: string }) =>
  request<User>('/admin/users', { method: 'POST', body: JSON.stringify(payload) })

export const updateUserRole = (id: string, role: string) =>
  request<User>(`/admin/users/${id}/role`, { method: 'PUT', body: JSON.stringify({ role }) })

export const updateUserStatus = (id: string, is_active: boolean) =>
  request<User>(`/admin/users/${id}/status`, { method: 'PUT', body: JSON.stringify({ is_active }) })

// ---- 权限管理（admin）----
export const listPermissions = (role?: string) =>
  request<Permission[]>(`/permissions${role ? `?role=${role}` : ''}`)

export const addPermission = (payload: { role: string; resource_type: string; resource_id: string }) =>
  request<Permission>('/permissions', { method: 'POST', body: JSON.stringify(payload) })

export const deletePermission = (id: string) =>
  request<null>(`/permissions/${id}`, { method: 'DELETE' })

// ---- 评测（admin）----
export const listEvalCases = (page = 1, pageSize = 100) =>
  request<Paged<EvalCase>>(`/eval/cases?page=${page}&page_size=${pageSize}`)

export const addEvalCase = (payload: { query_text: string; expected_sql?: string; expected_result?: Record<string, unknown> }) =>
  request<EvalCase>('/eval/cases', { method: 'POST', body: JSON.stringify(payload) })

export const deleteEvalCase = (id: string) =>
  request<null>(`/eval/cases/${id}`, { method: 'DELETE' })

export const runEval = () => request<EvalResult>('/eval/run', { method: 'POST' })

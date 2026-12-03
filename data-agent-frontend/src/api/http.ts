// 统一请求封装：自动带认证头，解析 {code, message, data}，统一错误处理
import { useAuthStore } from '@/stores/auth'

const BASE = '/api/v1'

interface ApiEnvelope<T> {
  code: number
  message: string
  data: T
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const auth = useAuthStore()
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (auth.token) headers['Authorization'] = `Bearer ${auth.token}`

  const res = await fetch(`${BASE}${path}`, { ...init, headers: { ...headers, ...(init?.headers as Record<string, string>) } })

  if (res.status === 401) {
    auth.logout()
    throw new Error('登录已过期，请重新登录')
  }

  const body = (await res.json().catch(() => null)) as ApiEnvelope<T> | null
  if (!res.ok || !body || body.code !== 0) {
    throw new Error(body?.message || `请求失败（HTTP ${res.status}）`)
  }
  return body.data
}

// SSE 流式查询：POST /query，逐事件回调
export async function streamQuery(
  query: string,
  sessionId: string | null,
  onEvent: (event: Record<string, unknown>) => void,
): Promise<void> {
  const auth = useAuthStore()
  const res = await fetch(`${BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${auth.token}` },
    body: JSON.stringify({ query, session_id: sessionId }),
  })

  if (!res.ok || !res.body) {
    if (res.status === 401) auth.logout()
    const body = await res.json().catch(() => null)
    throw new Error(body?.message || `查询失败（HTTP ${res.status}）`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const chunks = buffer.split('\n\n')
    buffer = chunks.pop() || ''
    for (const chunk of chunks) {
      const line = chunk.trim()
      if (!line.startsWith('data:')) continue
      const payload = line.slice(5).trim()
      if (!payload) continue
      try {
        onEvent(JSON.parse(payload))
      } catch {
        /* 忽略无法解析的事件 */
      }
    }
  }
}

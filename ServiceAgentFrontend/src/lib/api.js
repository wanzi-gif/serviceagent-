import {
  DEMO_EVALUATION,
  DEMO_HEALTH,
  DEMO_KNOWLEDGE_STATS,
  DEMO_MONITOR,
  DEMO_SKILLS,
  demoChat,
  demoLookupTrace,
  demoSearch
} from './demoData'

// Base URL resolution order: runtime-injected config -> build-time env -> same-origin reverse proxy.
const API_BASE_URL =
  runtimeConfig().apiUrl || import.meta.env.VITE_API_URL || '/api'

// 静态演示模式：GitHub Pages 等无后端环境下使用预录数据渲染界面。
export function isDemoMode() {
  return runtimeConfig().demo === true || import.meta.env.VITE_DEMO === '1'
}

function demoDelay(value, ms = 260) {
  return new Promise(resolve => setTimeout(() => resolve(value), ms))
}

// 请求超时（毫秒）。
// 不加超时的话，LLM 或依赖服务卡住时 fetch 会一直挂着，
// 界面永远停在「处理中」，用户既拿不到结果也没法取消。
// /chat 实测单次约 18 秒（要跑意图识别 + 知识检索 + Agent 编排），
// 评测会串行跑多组用例，这两类单独放宽；其余交互类接口 30 秒足够。
const DEFAULT_TIMEOUT_MS = 30_000
const CHAT_TIMEOUT_MS = 90_000
const EVAL_TIMEOUT_MS = 180_000

export function createInitialSettings() {
  const saved = readSettings()
  return {
    userId: saved.userId || 'u1001',
    conversationId: saved.conversationId || ''
  }
}

export function saveSettings(settings) {
  localStorage.setItem('serviceagent.frontend.settings', JSON.stringify(settings))
}

export function apiBaseUrl() {
  if (isDemoMode()) return '在线服务'
  return normalizeBaseUrl(API_BASE_URL)
}

export function requestHealth() {
  if (isDemoMode()) return Promise.resolve(DEMO_HEALTH)
  return requestJson('/health')
}

export function requestMonitor() {
  if (isDemoMode()) return Promise.resolve(DEMO_MONITOR)
  return requestJson('/monitor')
}

export function requestSkills() {
  if (isDemoMode()) return Promise.resolve(DEMO_SKILLS)
  return requestJson('/skills')
}

export function reloadSkills() {
  if (isDemoMode()) return demoDelay(DEMO_SKILLS, 120)
  return requestJson('/skills/reload', { method: 'POST' })
}

export function requestKnowledgeStats() {
  if (isDemoMode()) return Promise.resolve(DEMO_KNOWLEDGE_STATS)
  return requestJson('/knowledge/stats')
}

export function runEvaluation(body = null) {
  if (isDemoMode()) return demoDelay(DEMO_EVALUATION, 420)
  return requestJson('/eval/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
    timeout: EVAL_TIMEOUT_MS
  })
}

export function requestSearch(query, topK = 5) {
  if (isDemoMode()) return demoDelay(demoSearch(query), 180)
  const params = new URLSearchParams({ query, top_k: String(topK) })
  return requestJson(`/search?${params}`, { method: 'POST' })
}

export async function requestChat(settings, message) {
  if (isDemoMode()) {
    const raw = demoChat(settings, message)
    return demoDelay(normalizeChatResponse(raw), 320)
  }
  const raw = await requestJson('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      user_id: settings.userId || 'anonymous',
      conv_id: settings.conversationId || undefined
    }),
    timeout: CHAT_TIMEOUT_MS
  })
  return normalizeChatResponse(raw)
}

export async function requestToolTrace(requestId) {
  if (!requestId) return null
  if (isDemoMode()) {
    const raw = demoLookupTrace(requestId)
    if (!raw) return null
    return demoDelay(normalizeToolTraceResponse(raw), 80)
  }
  const raw = await requestJson(`/trace/tool/${encodeURIComponent(requestId)}`)
  return normalizeToolTraceResponse(raw)
}

export function addKnowledge(documents) {
  if (isDemoMode()) {
    return Promise.resolve({
      success: true,
      demo: true,
      message: `演示环境：未写入真实知识库（收到 ${documents?.length || 0} 篇文档）`
    })
  }
  return requestJson('/knowledge/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ documents })
  })
}

export function uploadKnowledge(file) {
  if (isDemoMode()) {
    return Promise.resolve({
      success: true,
      demo: true,
      message: `演示环境：未上传真实文件（${file?.name || '未知文件'}）`
    })
  }
  const form = new FormData()
  form.append('file', file)
  return requestJson('/knowledge/upload', { method: 'POST', body: form })
}

function normalizeChatResponse(raw) {
  return {
    conversationId: raw.conv_id || '',
    requestId: raw.request_id || '',
    response: raw.response || '',
    intent: raw.intent || 'other',
    intentGroup: raw.intent_group || 'other',
    agentType: raw.agent_type || '',
    agentTypes: raw.agent_types || [],
    primaryAgent: raw.primary_agent || '',
    supportingAgents: raw.supporting_agents || [],
    routingReason: raw.routing_reason || '',
    routingConfidence: Number(raw.routing_confidence ?? 0),
    entities: raw.entities || {},
    intentConfidence: Number(raw.intent_confidence ?? 0),
    intentSourceScores: raw.intent_source_scores || {},
    escalated: Boolean(raw.escalated),
    latencyMs: Number(raw.latency_ms ?? 0),
    knowledgeUsed: Boolean(raw.knowledge_used),
    knowledgePrefetch: raw.knowledge_prefetch || null,
    raw
  }
}

function normalizeToolTraceResponse(raw) {
  const trace = raw?.trace || {}
  return {
    requestId: raw?.request_id || '',
    found: Boolean(raw?.found),
    trace: {
      ...trace,
      toolsUsed: trace.tools_used || [],
      toolCalls: trace.tool_calls || []
    },
    raw
  }
}

async function requestJson(path, options = {}) {
  const { timeout = DEFAULT_TIMEOUT_MS, ...fetchOptions } = options
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeout)

  let response
  let text
  try {
    response = await fetch(`${apiBaseUrl()}${path}`, {
      ...fetchOptions,
      signal: controller.signal
    })
    // 响应体读取同样受超时约束：连接已建立但服务端迟迟不吐数据时，
    // 若只给 fetch 加 signal、不给 text() 兜底，依然会无限等待。
    text = await response.text()
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw new Error(`请求超时：${Math.round(timeout / 1000)} 秒内没有收到响应`)
    }
    throw error
  } finally {
    clearTimeout(timer)
  }

  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }
  if (!response.ok) {
    const detail = typeof data === 'string' ? data : JSON.stringify(data)
    throw new Error(`${response.status} ${response.statusText}: ${detail}`)
  }
  return data
}

function normalizeBaseUrl(value) {
  return String(value || '').replace(/\/+$/, '')
}

function readSettings() {
  try {
    return JSON.parse(localStorage.getItem('serviceagent.frontend.settings') || '{}')
  } catch {
    return {}
  }
}

function runtimeConfig() {
  if (typeof window === 'undefined') return {}
  return window.__SERVICEAGENT_CONFIG__ || {}
}

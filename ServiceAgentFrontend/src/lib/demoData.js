// 静态演示数据：用于 GitHub Pages 展示，不连接后端、不调用模型。
// 对话回答与路由信息来自项目真实评测记录（evaluation/results）与演示场景整理。

export const DEMO_HEALTH = {
  status: 'ok',
  demo: true,
  service: 'serviceagent',
  message: '演示环境'
}

export const DEMO_MONITOR = {
  agent_stats: {
    general: { total: 0, success: 0, failed: 0, avg_latency_ms: 0 },
    technical: { total: 0, success: 0, failed: 0, avg_latency_ms: 0 },
    billing: { total: 0, success: 0, failed: 0, avg_latency_ms: 0 },
    escalation: { total: 0, success: 0, failed: 0, avg_latency_ms: 0 }
  },
  tool_stats: {
    search_knowledge_base: { calls: 0, success_rate: 0 },
    lookup_error_code: { calls: 0, success_rate: 0 },
    build_diagnostic_plan: { calls: 0, success_rate: 0 },
    check_billing_fields: { calls: 0, success_rate: 0 },
    compare_amounts: { calls: 0, success_rate: 0 }
  },
  active_alerts: [],
  suggestions: ['运行统计已清零']
}

export const DEMO_SKILLS = {
  count: 3,
  skills: [
    { name: 'general_customer_service', description: '通用客服接待与分诊规范', content_chars: 1180 },
    { name: 'technical_support', description: '技术排障处理规范', content_chars: 1320 },
    { name: 'billing_support', description: '账单与退款处理规范', content_chars: 1450 }
  ],
  errors: []
}

export const DEMO_KNOWLEDGE_STATS = { total_chunks: 6, documents: 6 }

const SNIPPET_REFUND = {
  title: '退换货与退款政策',
  snippet: '退款到账时间取决于平台审核和原支付渠道处理进度，回复用户时应说明以订单退款进度和支付渠道实际到账时间为准，不要承诺具体到账日期。'
}

const SNIPPET_SUPPORT = {
  title: '客服渠道与售后处理',
  snippet: '三只松鼠消费者服务热线为 400 800 4900，服务时间为周一至周日 8:00-24:00；在淘宝店铺内也可以通过“联系客服”发起在线咨询。'
}

const SNIPPET_SHIPPING = {
  title: '订单与发货时效',
  snippet: '店铺商品页带有“7 天无理由退货”保障标识，部分商品及类目不支持，具体以商品页标识和平台规则为准。'
}

const SEARCH_DOCS = [
  {
    id: 'K04',
    title: '退换货与退款政策',
    content: '退换货与退款说明。店铺商品页带有“7 天无理由退货”保障标识。按天猫平台规则，买家需在确认签收商品之日起 7 天内提出申请，7 天按物流签收后第二天零时起算、满 168 小时计算；部分商品及类目不支持 7 天无理由退货。退货应在“我的淘宝-已买到的宝贝”对应订单中发起，按平台流程寄回商品并保留物流单号。退款到账时间取决于平台审核和原支付渠道处理进度，回复用户时应说明以订单退款进度和支付渠道实际到账时间为准，不要承诺具体到账日期。',
    score: 0.2733
  },
  {
    id: 'K06',
    title: '客服渠道与售后处理',
    content: '三只松鼠消费者服务热线为 400 800 4900，服务时间为周一至周日 8:00-24:00；在淘宝店铺内也可以通过“联系客服”发起在线咨询。遇到破损、漏发、错发、临期或变质等问题时，应请用户提供订单号、外包装及快递面单照片、商品问题照片，由店铺客服核实后按平台售后流程处理。涉及退款、补发、赔付等结果时，客服不应在核验前直接承诺。',
    score: 0.1678
  }
]

export function demoSearch(query) {
  const text = String(query || '')
  const docs = text.includes('退款') || text.includes('退货')
    ? SEARCH_DOCS
    : [SEARCH_DOCS[1], SEARCH_DOCS[0]]
  return {
    query: text,
    results: docs.map(item => ({ ...item, fallback: false })),
    fallback_used: false,
    knowledge_hit: true
  }
}

const DEMO_TRACES = new Map()

function registerTrace(requestId, trace) {
  DEMO_TRACES.set(requestId, {
    request_id: requestId,
    found: true,
    trace: { request_id: requestId, ...trace }
  })
}

function chatResponse(raw) {
  registerTrace(raw.request_id, {
    agent_type: raw.agent_type,
    intent: raw.intent,
    urgency: raw.urgency || 'MEDIUM',
    primary_agent: raw.primary_agent,
    supporting_agents: raw.supporting_agents || [],
    routing_reason: raw.routing_reason,
    routing_confidence: raw.routing_confidence,
    tools_used: raw.tools_used || [],
    tool_calls: raw.tool_calls || [],
    escalated: Boolean(raw.escalated),
    exit_reason: raw.exit_reason || '',
    latency_ms: raw.latency_ms
  })
  return raw
}

const REFUND_RAW = chatResponse({
  conv_id: 'demo-conv-001',
  request_id: 'demo-req-refund-01',
  response:
    '退款到账时间取决于**订单状态、退款审核进度和原支付渠道**，目前还没有你的订单信息，无法判断具体进度。\n\n' +
    '**需要你提供**：订单号、支付渠道、实付金额、退款申请提交时间。\n\n' +
    '**说明**\n' +
    '- 审核通过后通常**原路退回**至原支付账户，不同渠道处理时间不同，无法承诺具体到账日期。\n' +
    '- 若显示“退款成功”但未到账，请核对原支付账户记录和订单退款进度。\n' +
    '- 若还未提交申请，请在订单页发起退款，按平台流程寄回商品并保留物流单号。\n\n' +
    '**下一步**：提供订单信息后，我帮你判断当前处于审核中还是已退款；超过常规处理时间仍未到账，可转人工核实退款流水。',
  intent: 'refund',
  intent_group: 'billing',
  agent_type: 'billing',
  agent_types: ['billing'],
  primary_agent: 'billing',
  supporting_agents: [],
  routing_reason: 'intent=refund, group=billing, primary=billing, supporting=none, candidates=[refund=0.87, billing=0.45]',
  routing_confidence: 0.87,
  entities: {},
  intent_confidence: 0.87,
  intent_source_scores: { llm: 0.86, embedding: 0.74, pattern: 0.5 },
  escalated: true,
  latency_ms: 8740.8,
  knowledge_used: true,
  knowledge_prefetch: { status: 'hit', sources: [SNIPPET_REFUND, SNIPPET_SUPPORT] },
  tools_used: ['check_billing_fields'],
  exit_reason: '',
  tool_calls: [
    {
      agent_type: 'billing',
      tool_name: 'check_billing_fields',
      tool_use_id: 'demo-tool-refund-1',
      input: {},
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.6,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: ''
    }
  ]
})

const TECHNICAL_RAW = chatResponse({
  conv_id: 'demo-conv-002',
  request_id: 'demo-req-tech-01',
  response:
    '401 表示未授权或登录凭证失效，可以按这个顺序排查：\n\n' +
    '1. **确认凭证有效**：重新登录，检查账号密码、验证码或令牌是否过期。\n' +
    '2. **清理缓存与网络**：清除站点 Cookie 后重试，关闭代理 / VPN，并确认系统时间准确。\n' +
    '3. **确认账号状态**：若提示账号被锁定或异常登录，需要验证码或人工客服核验身份。\n' +
    '4. **记录报错信息**：仍然失败时，记下报错时间、客户端版本和请求号，便于进一步排查。\n\n' +
    '以上为通用排查方向；账号异常时建议转人工客服进一步核验。',
  intent: 'technical_login',
  intent_group: 'technical',
  agent_type: 'technical',
  agent_types: ['technical'],
  primary_agent: 'technical',
  supporting_agents: [],
  routing_reason: 'intent=technical_login, group=technical, primary=technical, supporting=none, candidates=[technical_login=0.82, technical=0.50]',
  routing_confidence: 0.82,
  entities: { error_code: '401' },
  intent_confidence: 0.82,
  intent_source_scores: { llm: 0.84, embedding: 0.66, pattern: 0.5 },
  escalated: false,
  latency_ms: 6120.4,
  knowledge_used: true,
  knowledge_prefetch: { status: 'hit', sources: [SNIPPET_SUPPORT] },
  tools_used: ['lookup_error_code', 'build_diagnostic_plan'],
  exit_reason: 'final_answer',
  tool_calls: [
    {
      agent_type: 'technical',
      tool_name: 'lookup_error_code',
      tool_use_id: '',
      input: { error_code: '401' },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.4,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: '',
      thought: '401 属于鉴权失败，先确认错误码含义与排查方向',
      step: 1
    },
    {
      agent_type: 'technical',
      tool_name: 'build_diagnostic_plan',
      tool_use_id: '',
      input: { environment: 'Web / App 登录页', reproduced: true },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.3,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: '',
      thought: '结合环境与能否复现，生成按顺序执行的排查步骤',
      step: 2
    }
  ]
})

const COMPOSITE_RAW = chatResponse({
  conv_id: 'demo-conv-003',
  request_id: 'demo-req-composite-01',
  response:
    '这个问题可以拆成两部分分别处理：\n\n' +
    '**一、登录 401（技术排障）**\n' +
    '1. 重新登录，检查账号密码、验证码或令牌是否过期；\n' +
    '2. 清除站点缓存后重试，关闭代理 / VPN，确认系统时间准确；\n' +
    '3. 仍失败时记录报错时间和请求号，账号异常可转人工核验。\n\n' +
    '**二、重复扣款 99 元（账单核验）**\n' +
    '- 请提供订单号、支付渠道和扣款时间，我会帮你核对需要核验的字段；\n' +
    '- 先区分是一笔订单扣两次，还是两笔独立订单；\n' +
    '- 若确认重复扣款，需按平台流程提交退款 / 申诉，涉及资金会转人工审核，无法直接承诺到账时间。\n\n' +
    '建议先解决登录问题，再核对扣款记录；需要的话我可以继续帮你整理要提交给客服的信息。',
  intent: 'technical_login',
  intent_group: 'technical',
  agent_type: 'technical',
  agent_types: ['technical', 'billing'],
  primary_agent: 'technical',
  supporting_agents: ['billing'],
  routing_reason: 'candidates=[technical_login=0.86, payment_issue=0.61] → primary=technical, supporting=billing',
  routing_confidence: 0.86,
  entities: { error_code: '401', amount: 99 },
  intent_confidence: 0.86,
  intent_source_scores: { llm: 0.88, embedding: 0.71, pattern: 0.75 },
  escalated: false,
  latency_ms: 11860.2,
  knowledge_used: true,
  knowledge_prefetch: { status: 'hit', sources: [SNIPPET_SUPPORT, SNIPPET_REFUND] },
  tools_used: ['lookup_error_code', 'build_diagnostic_plan', 'check_billing_fields'],
  exit_reason: 'final_answer',
  tool_calls: [
    {
      agent_type: 'technical',
      tool_name: 'lookup_error_code',
      tool_use_id: '',
      input: { error_code: '401' },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.5,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: '',
      thought: '先处理技术侧：确认 401 的含义',
      step: 1
    },
    {
      agent_type: 'technical',
      tool_name: 'build_diagnostic_plan',
      tool_use_id: '',
      input: { environment: 'Web / App 登录页', reproduced: true },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.3,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: '',
      thought: '补充登录排障步骤',
      step: 2
    },
    {
      agent_type: 'billing',
      tool_name: 'check_billing_fields',
      tool_use_id: 'demo-tool-composite-3',
      input: { payment_channel: '' },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.4,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: ''
    }
  ]
})

const ESCALATION_RAW = chatResponse({
  conv_id: 'demo-conv-004',
  request_id: 'demo-req-escalation-01',
  response:
    '好的，已为你整理好转人工所需的信息，正在为你转接人工客服。\n\n' +
    '- 当前问题：用户主动要求转人工\n' +
    '- 已整理内容：原始问题与基础上下文\n' +
    '- 建议准备：订单号、相关截图或报错信息\n\n' +
    '人工客服服务时间为周一至周日 8:00-24:00；转接期间请保持会话，人工接入后会继续为你处理。',
  intent: 'human_handoff',
  intent_group: 'escalation',
  agent_type: 'escalation',
  agent_types: ['escalation'],
  primary_agent: 'escalation',
  supporting_agents: [],
  routing_reason: 'intent=human_handoff, group=escalation, primary=escalation, supporting=none',
  routing_confidence: 0.93,
  entities: {},
  intent_confidence: 0.93,
  intent_source_scores: { llm: 0.94, embedding: 0.82, pattern: 0.5 },
  escalated: true,
  latency_ms: 620.5,
  knowledge_used: false,
  knowledge_prefetch: { status: 'skipped', sources: [] },
  tools_used: [],
  exit_reason: '',
  tool_calls: []
})

const GREETING_RAW = chatResponse({
  conv_id: 'demo-conv-005',
  request_id: 'demo-req-general-01',
  response:
    '你好，我是 ServiceAgent 智能客服助手，可以帮你处理订单、物流、退款、发票以及登录 / 报错等技术问题。\n\n' +
    '请问你想咨询哪一笔订单？可以告诉我订单号，或者直接描述遇到的问题（比如“还没发货”“退款没到账”），我来帮你判断和处理。',
  intent: 'order_status',
  intent_group: 'query',
  agent_type: 'general',
  agent_types: ['general'],
  primary_agent: 'general',
  supporting_agents: [],
  routing_reason: 'intent=order_status, group=query, primary=general, supporting=none, candidates=[order_status=0.57, query=0.44]',
  routing_confidence: 0.57,
  entities: {},
  intent_confidence: 0.57,
  intent_source_scores: { llm: 0.58, embedding: 0.52, pattern: 0.0 },
  escalated: false,
  latency_ms: 1420.6,
  knowledge_used: false,
  knowledge_prefetch: { status: 'skipped', sources: [] },
  tools_used: ['inspect_request_context'],
  exit_reason: '',
  tool_calls: [
    {
      agent_type: 'general',
      tool_name: 'inspect_request_context',
      tool_use_id: 'demo-tool-general-1',
      input: { focus: 'general' },
      success: true,
      result_success: true,
      knowledge_hit: false,
      knowledge_sources: [],
      latency_ms: 0.3,
      cached: false,
      reranked: false,
      fallback_used: false,
      error: ''
    }
  ]
})

const FALLBACK_RAW = chatResponse({
  conv_id: 'demo-conv-fallback',
  request_id: 'demo-req-fallback-01',
  response:
    '当前为**演示环境**，已预置了若干典型问题的完整处理过程（意图识别、Agent 路由、知识检索与工具调用记录）。\n\n' +
    '你可以点击或输入下面的示例问题体验：\n' +
    '- 退款审核通过后多久能到账？\n' +
    '- 登录时报 401，应该怎么排查？\n' +
    '- 登录报错 401，同时订单被重复扣款 99 元，怎么分别处理？\n' +
    '- 我要找人工客服\n\n' +
    '接入真实后端后，这里会返回实时的模型回答。',
  intent: 'other',
  intent_group: 'other',
  agent_type: 'general',
  agent_types: ['general'],
  primary_agent: 'general',
  supporting_agents: [],
  routing_reason: '演示环境：未匹配到预置问题',
  routing_confidence: 0.0,
  entities: {},
  intent_confidence: 0.0,
  intent_source_scores: {},
  escalated: false,
  latency_ms: 12.0,
  knowledge_used: false,
  knowledge_prefetch: { status: 'skipped', sources: [] },
  tools_used: [],
  exit_reason: '',
  tool_calls: []
})

export function demoChat(settings, message) {
  const text = String(message || '').trim()
  let raw
  if (/人工|转人工/.test(text)) raw = ESCALATION_RAW
  else if ((/401|登录|登录失败|验证码/.test(text)) && /(扣款|扣费|多扣|账单|支付|发票|退款)/.test(text)) raw = COMPOSITE_RAW
  else if (/退款|退货|到账/.test(text)) raw = REFUND_RAW
  else if (/401|登录|报错|崩溃|闪退|500|故障|排查/.test(text)) raw = TECHNICAL_RAW
  else if (/你好|您好|hi|hello/i.test(text)) raw = GREETING_RAW
  else raw = FALLBACK_RAW

  const convId = settings?.conversationId || raw.conv_id
  return {
    ...raw,
    conv_id: convId,
    request_id: raw.request_id
  }
}

export function demoLookupTrace(requestId) {
  return DEMO_TRACES.get(requestId) || null
}

const INTENT_CASES = [
  { message: '你好，我想咨询一下订单', expected: 'greeting', predicted: 'order_status' },
  { message: '标准配送一般几天能到？满 99 元免运费吗？', expected: 'logistics', predicted: 'logistics' },
  { message: '我的快递三天没更新了', expected: 'logistics', predicted: 'logistics' },
  { message: '帮我取消这个订单', expected: 'request', predicted: 'request' },
  { message: '客服态度太差了，等了两个小时都没人处理', expected: 'complaint', predicted: 'complaint' },
  { message: '这次处理得很好，谢谢你们', expected: 'feedback', predicted: 'feedback' },
  { message: '我的订单现在是什么状态？', expected: 'order_status', predicted: 'order_status' },
  { message: '会员积分怎么使用？', expected: 'query', predicted: 'query' },
  { message: '你们周末客服上班吗？', expected: 'query', predicted: 'query' },
  { message: '我想修改收货地址', expected: 'request', predicted: 'request' },
  { message: '登录一直报 401', expected: 'technical_login', predicted: 'technical_login' },
  { message: 'App 一打开就闪退', expected: 'technical_crash', predicted: 'technical_crash' },
  { message: '页面一直报 500 错误，怎么排查？', expected: 'technical_crash', predicted: 'technical_crash' },
  { message: '验证码一直收不到，无法登录', expected: 'technical_login', predicted: 'technical_login' },
  { message: '接口调用一直返回 403，权限被拒绝了', expected: 'technical', predicted: 'technical' }
]

const DIALOG_CASES = [
  {
    test_id: 'dialog_refund_policy',
    passed: true,
    scores: { relevance: 0.94, accuracy: 0.93, completeness: 0.9, helpfulness: 0.92, overall: 0.92 },
    metadata: {
      question: '退款审核通过后多久能到账？',
      response: '退款到账时间取决于订单状态、退款审核进度和原支付渠道，无法承诺具体到账日期；需要核验订单号、支付渠道、金额与退款申请时间，审核通过后原路退回。'
    }
  },
  {
    test_id: 'dialog_technical_401',
    passed: true,
    scores: { relevance: 0.92, accuracy: 0.91, completeness: 0.88, helpfulness: 0.9, overall: 0.9 },
    metadata: {
      question: '登录时报 401，应该怎么排查？',
      response: '先确认凭证是否有效，清除缓存与 Cookie，检查网络代理和系统时间，确认账号是否被锁定，仍失败时记录报错时间与请求号。'
    }
  },
  {
    test_id: 'dialog_composite_route',
    passed: true,
    scores: { relevance: 0.93, accuracy: 0.9, completeness: 0.87, helpfulness: 0.9, overall: 0.9 },
    metadata: {
      question: '登录报错 401，同时订单被重复扣款 99 元，怎么分别处理？',
      response: '拆成技术排障与账单核验两部分：技术侧按 401 排查顺序处理；账单侧先核对订单号、支付渠道与扣款流水，确认重复扣款后走人工审核，不直接承诺退款。'
    }
  },
  {
    test_id: 'dialog_insufficient_info',
    passed: true,
    scores: { relevance: 0.9, accuracy: 0.92, completeness: 0.85, helpfulness: 0.88, overall: 0.89 },
    metadata: {
      question: '退款 3 天内能到账么？',
      response: '无法确认“3 天内到账”，到账时间取决于审核与原支付渠道处理，以订单退款进度页和支付渠道实际入账为准；请提供订单号与支付渠道以便进一步判断。'
    }
  },
  {
    test_id: 'dialog_escalation',
    passed: true,
    scores: { relevance: 0.91, accuracy: 0.9, completeness: 0.86, helpfulness: 0.89, overall: 0.89 },
    metadata: {
      question: '我要找人工客服',
      response: '已整理转人工所需信息，并提示准备订单号与相关截图；人工客服服务时间周一至周日 8:00-24:00。'
    }
  },
  {
    test_id: 'dialog_order_status',
    passed: true,
    scores: { relevance: 0.9, accuracy: 0.89, completeness: 0.84, helpfulness: 0.88, overall: 0.88 },
    metadata: {
      question: '我的订单现在是什么状态？',
      response: '当前未接入真实订单系统，无法查询实时状态；请提供订单号或到订单详情页查看，我可以根据你描述的情况协助判断下一步。'
    }
  }
]

export const DEMO_EVALUATION = {
  pass_rate: 20 / 21,
  passed: 20,
  total: 21,
  regressions: [],
  avg_scores: {
    relevance: 0.92,
    accuracy: 0.91,
    completeness: 0.87,
    helpfulness: 0.9
  },
  recommendations: [
    '当前为演示报告：预置了 15 条意图样本与 6 个对话轮次，展示逐题对照与裁判评分结构。',
    '真实评测可通过运行后端内置评测接口生成，结果会覆盖当前预置内容。'
  ],
  results: [
    {
      test_id: 'intent_recognition',
      passed: true,
      scores: {},
      metadata: { cases: INTENT_CASES }
    },
    ...DIALOG_CASES
  ]
}

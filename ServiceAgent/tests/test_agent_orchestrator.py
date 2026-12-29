import asyncio
import json

from agents.agent_orchestrator import (
    AgentProfile,
    AgentResponse,
    AgentType,
    AgentOrchestrator,
    BillingAgent,
    EscalationAgent,
    GeneralAgent,
    Request,
    ResponseComposer,
    RoutingDecision,
    TechnicalAgent,
    build_shared_rag_tools,
)
from core.intent_recognizer import IntentCategory, UrgencyLevel


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

        class Messages:
            async def create(inner, **kwargs):
                self.calls.append(kwargs)
                if self.error:
                    raise self.error
                return self.response

        self.messages = Messages()


def make_request(**kwargs):
    values = {
        "message": "登录时报 401，同时这笔订单被重复扣款",
        "user_id": "u1",
        "conv_id": "c1",
        "intent": IntentCategory.TECHNICAL_LOGIN,
        "intent_group": "technical",
        "urgency": UrgencyLevel.HIGH,
        "intent_confidence": 0.92,
        "entities": {"error_code": ["401"], "amount": ["99 元"]},
    }
    values.update(kwargs)
    return Request(**values)


def test_agent_profiles_have_distinct_contracts_and_generation_config():
    assert isinstance(GeneralAgent.profile, AgentProfile)
    assert GeneralAgent.profile.role != TechnicalAgent.profile.role
    assert TechnicalAgent.profile.workflow != BillingAgent.profile.workflow
    assert TechnicalAgent.profile.temperature < GeneralAgent.profile.temperature
    assert "search_knowledge_base" in GeneralAgent.profile.tool_scope
    assert "lookup_error_code" in TechnicalAgent.profile.tool_scope
    assert "check_billing_fields" in BillingAgent.profile.tool_scope


def test_domain_agents_build_different_role_packets():
    req = make_request()
    general_packet = GeneralAgent(FakeClient(), "test-model")._build_role_packet(req)
    technical_packet = TechnicalAgent(FakeClient(), "test-model")._build_role_packet(req)
    billing_packet = BillingAgent(FakeClient(), "test-model")._build_role_packet(req)

    assert "triage_targets" in general_packet
    assert "diagnostic_fields" in technical_packet
    assert "verification_fields" in billing_packet
    assert general_packet != technical_packet != billing_packet


def test_escalation_agent_is_a_real_non_llm_handoff_node():
    client = FakeClient()
    agent = EscalationAgent(client, "test-model")

    result = asyncio.run(agent.handle(make_request(
        intent=IntentCategory.HUMAN_HANDOFF,
        urgency=UrgencyLevel.CRITICAL,
    )))

    assert result.success is True
    assert result.escalate is True
    assert "人工升级" in result.content
    assert client.calls == []


def test_composer_fallback_preserves_primary_and_supporting_results():
    composer = ResponseComposer(FakeClient(error=RuntimeError("provider down")), "test-model")
    req = make_request()
    responses = [
        AgentResponse(AgentType.TECHNICAL, "先排查 Token 是否过期。", True),
        AgentResponse(AgentType.BILLING, "请提供两笔扣款的时间和金额。", True),
    ]

    content = asyncio.run(composer.compose(req, responses))

    assert content.startswith("先排查 Token 是否过期。")
    assert "补充说明" in content
    assert "两笔扣款" in content


def test_routing_decision_can_target_escalation_pool():
    # Keep this assertion close to the public data contract used by the API.
    decision = RoutingDecision(
        primary_agent=AgentType.ESCALATION,
        reason="critical request",
        confidence=1.0,
    )
    assert decision.agent_types == [AgentType.ESCALATION]
    assert not decision.multi_agent


def _routing_orchestrator():
    orchestrator = AgentOrchestrator.__new__(AgentOrchestrator)
    orchestrator._pool = {
        AgentType.GENERAL: [object()],
        AgentType.TECHNICAL: [object()],
        AgentType.BILLING: [object()],
    }
    return orchestrator


def test_composite_request_routes_intent_candidate_as_supporting_agent():
    orchestrator = _routing_orchestrator()
    decision = orchestrator._route_decision(make_request(
        intent_candidates=[
            {"intent": IntentCategory.TECHNICAL_LOGIN, "confidence": 0.64},
            {"intent": IntentCategory.PAYMENT_ISSUE, "confidence": 0.42},
        ],
    ))

    assert decision.primary_agent is AgentType.TECHNICAL
    assert decision.supporting_agents == [AgentType.BILLING]
    assert decision.multi_agent is True
    assert decision.deferred_agents == []


def test_supporting_agent_comes_only_from_intent_candidates_not_keywords():
    orchestrator = _routing_orchestrator()
    # 消息里仍带"重复扣款"关键词，但候选里只有技术意图：不再用关键词兜出辅助 Agent。
    decision = orchestrator._route_decision(make_request(intent_candidates=[
        {"intent": IntentCategory.TECHNICAL_LOGIN, "confidence": 0.64},
    ]))

    assert decision.primary_agent is AgentType.TECHNICAL
    assert decision.supporting_agents == []


def test_supporting_agent_is_capped_at_one_and_third_domain_becomes_followup():
    orchestrator = _routing_orchestrator()
    decision = orchestrator._route_decision(make_request(
        intent=IntentCategory.QUERY,
        intent_group="query",
        intent_candidates=[
            {"intent": IntentCategory.QUERY, "confidence": 0.56},
            {"intent": IntentCategory.TECHNICAL_CRASH, "confidence": 0.49},
            {"intent": IntentCategory.PAYMENT_ISSUE, "confidence": 0.42},
        ],
    ))

    assert decision.primary_agent is AgentType.GENERAL
    assert decision.supporting_agents == [AgentType.TECHNICAL]
    assert decision.deferred_agents == [AgentType.BILLING]
    follow_up = orchestrator._follow_up_question(decision.deferred_agents)
    assert "账单/退款" in follow_up
    assert orchestrator._with_follow_up("主回复", decision.deferred_agents).startswith("主回复\n\n")


def test_same_domain_intent_candidates_collapse_into_one_agent():
    orchestrator = _routing_orchestrator()
    decision = orchestrator._route_decision(make_request(
        intent=IntentCategory.REFUND,
        intent_group="billing",
        intent_candidates=[
            {"intent": IntentCategory.REFUND, "confidence": 0.56},
            {"intent": IntentCategory.INVOICE, "confidence": 0.42},
        ],
    ))

    assert decision.primary_agent is AgentType.BILLING
    assert decision.supporting_agents == []


def test_other_intent_only_routes_to_general_without_supporting_agents():
    orchestrator = _routing_orchestrator()
    decision = orchestrator._route_decision(make_request(
        intent=IntentCategory.OTHER,
        intent_group="other",
        intent_confidence=0.7,
        intent_candidates=[
            {"intent": IntentCategory.TECHNICAL_LOGIN, "confidence": 0.6},
            {"intent": IntentCategory.PAYMENT_ISSUE, "confidence": 0.5},
        ],
    ))

    assert decision.primary_agent is AgentType.GENERAL
    assert decision.supporting_agents == []
    assert decision.deferred_agents == []


def test_agent_tool_scopes_are_real_and_isolated():
    general_tools = set(GeneralAgent(FakeClient(), "test-model").get_tools())
    technical_tools = set(TechnicalAgent(FakeClient(), "test-model").get_tools())
    billing_tools = set(BillingAgent(FakeClient(), "test-model").get_tools())
    escalation_tools = set(EscalationAgent(FakeClient(), "test-model").get_tools())

    assert general_tools == {"inspect_request_context", "suggest_required_fields"}
    assert technical_tools == {"lookup_error_code", "build_diagnostic_plan"}
    assert billing_tools == {"check_billing_fields", "compare_amounts"}
    assert escalation_tools == {"create_handoff_summary"}
    assert not general_tools & technical_tools
    assert not technical_tools & billing_tools


def test_shared_rag_tool_is_available_to_all_agents():
    class RagManager:
        async def search_with_rewrite(self, tool_name, query, top_k=5):
            return type(
                "Result",
                (),
                {"success": True, "data": [{"title": "退款政策", "content": "7 天内可退款"}], "reranked": True},
            )()

    shared = build_shared_rag_tools(RagManager())

    general = GeneralAgent(FakeClient(), "test-model")
    technical = TechnicalAgent(FakeClient(), "test-model")
    billing = BillingAgent(FakeClient(), "test-model")
    escalation = EscalationAgent(FakeClient(), "test-model")

    for agent in (general, technical, billing, escalation):
        agent.set_shared_tools(shared)
        tools = agent.get_tools()
        assert "search_knowledge_base" in tools


def test_tool_input_validation_rejects_unknown_fields():
    agent = TechnicalAgent(FakeClient(), "test-model")
    spec = agent.get_tools()["lookup_error_code"]

    try:
        agent._validate_tool_input(spec, {"error_code": "401", "secret": "nope"})
    except ValueError as exc:
        assert "不允许的工具参数" in str(exc)
    else:
        raise AssertionError("unknown tool fields should be rejected")


class ScriptedClient:
    """按脚本依次返回响应；repeat_last 时最后一个响应无限重复，用于模拟工具轮数耗尽。"""

    def __init__(self, responses, repeat_last=False):
        self.calls = []
        self.last = None
        self._responses = list(responses)
        self._repeat_last = repeat_last

    @property
    def messages(self):
        return _ScriptedMessages(self)


class _ScriptedMessages:
    def __init__(self, owner):
        self._owner = owner

    async def create(self, **kwargs):
        owner = self._owner
        owner.calls.append(kwargs)
        if owner._responses:
            if owner._repeat_last and len(owner._responses) == 1:
                owner.last = owner._responses[0]
            else:
                owner.last = owner._responses.pop(0)
        elif not owner._repeat_last:
            raise AssertionError("脚本响应已用尽")
        return owner.last


def text_response(text="已根据 401 错误码给出排查建议。"):
    return type("Response", (), {"content": [{"type": "text", "text": text}]})()


def tool_use_response(name="lookup_error_code", args=None, tool_use_id="toolu_1"):
    block = type(
        "ToolUseBlock",
        (),
        {"type": "tool_use", "id": tool_use_id, "name": name, "input": args or {"error_code": "401"}},
    )()
    return type("Response", (), {"content": [block]})()


def react_action(name="lookup_error_code", args=None, thought="先查错误码"):
    return text_response(json.dumps({
        "thought": thought,
        "action": {"tool": name, "args": args if args is not None else {"error_code": "401"}},
    }, ensure_ascii=False))


def react_final(answer="已根据 401 错误码给出排查建议。", thought="已有足够信息"):
    return text_response(json.dumps({"thought": thought, "final_answer": answer}, ensure_ascii=False))


def test_react_round_trip_executes_only_whitelisted_tool():
    client = ScriptedClient([react_action(), react_final()])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    assert response.success is True
    assert response.tools_used == ["lookup_error_code"]
    assert response.exit_reason == "final_answer"
    assert len(client.calls) == 2
    # ReAct 模式不向模型下发原生 tools，改为在 system prompt 里给工具清单与 JSON 格式要求
    assert "tools" not in client.calls[0]
    assert "lookup_error_code" in client.calls[0]["system"]
    assert "observation" in str(client.calls[1]["messages"])


def test_rag_trace_only_exposes_bounded_real_evidence():
    class RagManager:
        async def search_with_rewrite(self, tool_name, query, top_k=5):
            from mcp.tool_manager import ToolResult

            return ToolResult(
                success=True,
                tool_name=tool_name,
                data=[
                    {"title": "退款政策", "content": "原" * 600},
                    {"title": "降级提示", "content": "稍后重试", "fallback": True},
                ],
                fallback_used=True,
            )

    client = ScriptedClient([
        tool_use_response("search_knowledge_base", {"query": "退款"}),
        text_response("已查到退款政策"),
    ])
    agent = BillingAgent(client, "test-model")
    agent.set_shared_tools(build_shared_rag_tools(RagManager()))
    response = asyncio.run(agent.handle(make_request()))
    assert response.success
    trace, = response.tool_traces
    assert trace["knowledge_hit"] and trace["fallback_used"]
    assert trace["knowledge_sources"] == [{"title": "退款政策", "snippet": "原" * 500}]


def test_successful_tool_round_trip_reports_tool_traces():
    client = ScriptedClient([
        react_action(args={"error_code": "401"}, thought="401 属于鉴权问题，先查错误码"),
        react_final(),
    ])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    # 回归点：轨迹曾写在实例字段上，成功路径不赋值导致 traces 永远为空。
    assert len(response.tool_traces) == 1
    trace = response.tool_traces[0]
    assert trace["agent_type"] == "technical"
    assert trace["tool_name"] == "lookup_error_code"
    assert trace["input"] == {"error_code": "401"}
    assert trace["success"] is True
    assert trace["thought"] == "401 属于鉴权问题，先查错误码"
    assert trace["step"] == 1
    assert trace["latency_ms"] >= 0


def test_react_exhausted_steps_keep_traces_and_do_not_leak_to_next_request():
    # 3 步用满后，收尾调用仍返回 action（非 final）→ 判定为步数耗尽失败
    client = ScriptedClient([
        react_action(args={"error_code": "401"}, thought="第一步"),
        react_action(args={"error_code": "403"}, thought="第二步"),
        react_action(args={"error_code": "500"}, thought="第三步"),
    ], repeat_last=True)
    agent = TechnicalAgent(client, "test-model")

    failed = asyncio.run(agent.handle(make_request()))
    assert failed.success is False
    assert failed.exit_reason == "max_steps"
    # 回归点：轮数耗尽时轨迹必须随异常一起冒泡，而不是丢弃。
    assert failed.tools_used == ["lookup_error_code"] * 3
    assert len(failed.tool_traces) == 3

    agent._client = ScriptedClient([react_final("无需工具的直接回复。")])
    clean = asyncio.run(agent.handle(make_request()))
    assert clean.success is True
    assert clean.content == "无需工具的直接回复。"
    # 回归点：轨迹不得残留在共享的 Agent 实例上并串到下一次请求。
    assert clean.tools_used == []
    assert clean.tool_traces == []


def test_react_duplicate_action_is_not_executed_twice_and_exits_for_final_answer():
    client = ScriptedClient([
        react_action(),
        react_action(),
        react_action(),
        react_final("重复调用后基于已有结果收尾。"),
    ])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    assert response.success is True
    assert response.tools_used == ["lookup_error_code"]
    assert len(response.tool_traces) == 1
    assert response.exit_reason == "duplicate_action"
    assert response.content == "重复调用后基于已有结果收尾。"


def test_react_retries_once_on_invalid_format_then_succeeds():
    client = ScriptedClient([text_response("这不是 JSON"), react_final("纠正格式后的回复。")])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    assert response.success is True
    assert response.content == "纠正格式后的回复。"
    assert response.exit_reason == "final_answer"
    assert len(client.calls) == 2


def test_react_parse_failure_after_retry_fails_with_parse_error():
    client = ScriptedClient([text_response("坏格式一"), text_response("坏格式二")])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    assert response.success is False
    assert response.exit_reason == "parse_error"


def test_react_rejects_tool_outside_whitelist():
    client = ScriptedClient([
        react_action("delete_order", {"order_id": "SF1"}, thought="越权尝试"),
        react_final("只能使用白名单工具。"),
    ])
    agent = TechnicalAgent(client, "test-model")
    response = asyncio.run(agent.handle(make_request()))

    assert response.success is True
    assert response.tools_used == []
    trace, = response.tool_traces
    assert trace["tool_name"] == "delete_order"
    assert trace["success"] is False
    assert "白名单" in trace["error"]

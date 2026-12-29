# ServiceAgent：四个 Agent 当前执行流程

基于当前工作区实现绘制，包含未提交的 ReAct 变更。此目录仅新增说明和图，不修改 Agent 实现。

打开 [图集](index.html) 可浏览全部图片；SVG 适合放入演示文稿或继续编辑，PNG 为 2 倍分辨率。

| Agent | 当前执行模式 | 图 |
| --- | --- | --- |
| GeneralAgent | 原生 Tool Calling，最多 3 次模型调用；单次可串行执行多个工具 | [SVG](01-general-agent.svg) / [PNG](01-general-agent.png) |
| TechnicalAgent | 显式 JSON ReAct，最多 3 个决策步；每步一个动作，带去重、格式修正和强制收尾 | [SVG](02-technical-agent-react.svg) / [PNG](02-technical-agent-react.png) |
| BillingAgent | 原生 Tool Calling；字段检查、金额算术、政策检索，不操作真实账单 | [SVG](03-billing-agent.svg) / [PNG](03-billing-agent.png) |
| EscalationAgent | 覆盖 handle()，提取字段并拼接固定回复，不调用 LLM 或工具 | [SVG](04-escalation-agent.svg) / [PNG](04-escalation-agent.png) |

## 阅读口径

- 蓝色实线：正常执行或结果回传；琥珀色虚线：异常、终止或未接入边界，具体含义见对应标注。
- General 与 Billing 共享原生执行循环，内部差异是角色输入、提示词、工具集与业务输出；没有额外硬编码的领域状态机。
- 业务 workflow 是 system prompt 的指导文本，不是代码强制按序执行的节点。匹配的 Skills 也是提示词注入；不画成额外程序调用。
- 原生模式最多 3 次模型调用，不等于 3 个工具。第 3 次仍要求工具时，工具执行完后抛出 ToolRoundExhausted，不额外请求模型总结。
- 技术模式最多 3 个正常决策步，不等于最多 3 次 LLM 请求。每步格式错误可额外修正一次，用尽步数或连续重复动作后可额外调用一次强制收尾。
- 技术模式的重复动作不会真正执行工具，但仍占决策步；连续两次重复触发强制收尾。图中只展示控制流与可观测结果，不展开模型内部推理内容。
- 工具错误先转换为结果回传给模型；并非任意工具错误都立即触发 Agent 降级。Technical/Billing 返回失败时，Orchestrator 才尝试 General 降级。
- 当前没有统一的工具调用超时预算。图中没有套用参考图的“5 轮模型 / 8 次工具 / 20 秒 / 45 秒”等示例配置。
- escalate 由 BaseAgent 对回答中的关键词检测产生，不等于真实人工接单。EscalationAgent 固定返回 escalate=True，但没有创建实际工单或进入人工队列。
- 升级 Agent 的 get_tools() 虽声明了工具，但实际覆盖的 handle() 不会执行这些工具、LLM 或动态 Skills 提示构建。

## 代码依据

- [BaseAgent.handle 与原生循环](../../ServiceAgent/agents/agent_orchestrator.py#L231)
- [显式 ReAct 循环](../../ServiceAgent/agents/agent_orchestrator.py#L325)
- [统一工具执行与校验](../../ServiceAgent/agents/agent_orchestrator.py#L515)
- [四个 Agent 的角色和工具定义](../../ServiceAgent/agents/agent_orchestrator.py#L649)
- [人工升级的实际 handle](../../ServiceAgent/agents/agent_orchestrator.py#L779)
- [Orchestrator 失败降级](../../ServiceAgent/agents/agent_orchestrator.py#L1317)
- [领域工具的实际实现](../../ServiceAgent/agents/tools.py#L61)

## 重新生成

在仓库根目录运行：

```powershell
python docs/agent-flows/generate_diagrams.py
```

依赖 Pillow。默认使用 Windows 的微软雅黑字体。脚本同时生成 SVG、PNG、总览图、静态 HTML 图集，并检查 SVG XML 与文本宽度。

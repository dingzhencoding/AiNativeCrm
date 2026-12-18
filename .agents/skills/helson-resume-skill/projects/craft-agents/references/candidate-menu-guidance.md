# Craft Agents Candidate Menu Guidance

本文件只定义 Craft Agents 适配器的差异化候选方向。候选数量、字段、STAR、主卖点与最终组合由通用 `references/agent-project-modeling.md` 和 `references/star-bullet-writing.md` 约束。

## Base Positioning

- 默认对外项目名：`多后端智能工作台`。
- 项目简介：面向桌面端、Web 与无头服务提供一致的 Agent 会话能力，通过来源装配、Tool Calling、Context Loading、Permission Harness、Session Runtime 和 Contract Eval 形成可复用 Harness。
- 不得在可贴简历中使用 Craft Agents、CraftAgents 或“基于 Craft Agents”。

## Candidate Directions

### 能力与知识接入

1. `MCP Source Hub`：ServerBuilder、Source Config、Credential Store、stdio/HTTP Server、Tool Namespace。
2. `API Tool Factory`：Source Schema、path/method/params、Credential Resolver、createApiServer。
3. `Tool Calling Context`：SessionToolContext、sessionId、workspacePath、filesystem、callback、AgentEvent。
4. `MCP Credential Broker`：Credential Store、AuthRequest、OAuth/PKCE、Refresh Pipeline、短期 Token。

### Agent Harness 与 Runtime

1. `Agent Backend Harness`：AgentBackend、ClaudeAgent/PiAgent Adapter、AgentEvent、启动/流式/取消/清理边界。
2. `Agent Loop Template`：BaseAgent、Template Method、Hook、Abort、finally 释放。
3. `Context Loader`：Workspace Discovery、AGENTS、Block Composer、Cache Policy。
4. `Tool Guard Harness`：Permission Mode、PreToolUse、Hook、ask/allow/deny、Session Event。
5. `Session Runtime`：SessionManager、Workspace Path、Task State、暂停/恢复/销毁。

### Agent Eval 与质量保障

1. `Channel Contract Eval`：ElectronAPI、IPC Channel Map、Handler、parity test、CI 阻断。
2. `RPC Regression Eval`：共享 DTO、IPC/WebSocket Transport、Server Handler、错误语义对比。
3. `Agent Trace Benchmark`：Backend Fixture、AgentEvent Normalizer、Trace、Renderer State Snapshot。

无用户选择时的默认组合倾向：MCP Source Hub、Agent Backend Harness、Context Loader、Tool Guard Harness、Channel Contract Eval。这只是起点，最终仍受 JD、Ownership 和证据门控。

## Scenario Renaming

- 金融：`多源金融研究工作台`，优先 Finance MCP Hub、Research Context Loader、Claim Review Workflow、Finance Trace Benchmark。
- 电商：`电商运营协同工作台`，优先 Commerce Skill Hub、SKU Session Runtime、Action Guard Harness、Decision Trace Eval。
- 工业：`工业知识协同工作台`，优先 Industrial MCP Hub、Device Session Runtime、SOP Skill Loader、Industrial Tool Guard。
- 法律：`合同证据审查工作台`，优先 Legal Knowledge Base、Clause Tool Calling、Reviewer Harness、Legal Benchmark。
- 会计：`财务对账协同工作台`，优先 Accounting MCP Hub、Reconciliation Runtime、Posting Guard Harness、Closing Trace Eval。

场景候选必须同时保留 Craft Agents 的 Source、Harness、Session 或 Event 机制锚点与真实领域 Artifact；不得把 ServerBuilder 包装成现成行业 Connector。


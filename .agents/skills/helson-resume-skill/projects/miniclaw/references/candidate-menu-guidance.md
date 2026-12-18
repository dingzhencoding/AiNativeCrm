# MiniClaw Candidate Menu Guidance

本文件只定义 MiniClaw 适配器的差异化候选方向。候选数量、字段、STAR、主卖点与最终组合由通用 `references/agent-project-modeling.md` 和 `references/star-bullet-writing.md` 约束。

## Base Positioning

- 默认对外项目名：`企业多渠道智能任务平台`。
- 项目简介：面向企业通讯场景提供长期在线的智能任务执行能力，将消息入口、能力装载、上下文编排、Agent Runtime、状态恢复和评测组织为可独立演进的系统。
- 不得在可贴简历中使用 MiniClaw、Miniclaw 或“基于 MiniClaw”。

## Candidate Directions

### 能力与知识接入

1. `Skill Hub 能力解析`：Skills、MCP、Plugins、Tool Config、内容指纹、Tool Manifest。
2. `Channel Tool Adapter`：七类 IM 事件、Message Schema、发送/编辑/回调 Tool。
3. `Workspace Knowledge Base`：Workspace Memory、revision CAS、FTS5、历史修订。
4. `Session Identity Router`：Account Binding、Agent Profile、Workspace、Session Key。

### Agent Harness 与 Runtime

1. `Prompt Loader`：PromptPlan、Context Budget、块优先级、初始化阻断。
2. `Tool Registry`：Skill Hub、Workspace Policy、ACL、执行前工具清单。
3. `Session Scheduler`：Session Key、GroupQueue、Turn、steering、follow-up。
4. `Agent Runtime`：Runner Manager、暖进程、stdin/stdout、文件系统 IPC、异常恢复。
5. `Runtime State Ledger`：Inbox、Turn、Outbox、StreamingCard、uncertain、人工裁决。

### Agent Eval 与质量保障

1. `Agent Event Trace`：StreamEvent Schema、多端状态机、回放差异。
2. `Runtime Recovery Eval`：Runner 退出、网络超时、重复投递、重启、四账本快照。
3. `Stream Contract Eval`：共享事件类型、WebSocket Schema、Handler、端到端消费用例。

无用户选择时的默认组合倾向：Skill Hub 能力解析、Prompt Loader、Session Scheduler、Agent Runtime、Runtime Recovery Eval。这只是起点，最终仍受 JD、Ownership 和证据门控。

## Scenario Renaming

- 金融：`可追溯企业研究智能体`，优先 Knowledge Base、Prompt Loader、Workflow Runtime、Trace Eval。
- 电商：`零售经营决策智能体`，优先 SKU Knowledge Base、Workflow Runtime、Case Memory、Action Runtime。
- 工业：`工业设备调查智能体`，优先 Industrial MCP Adapter、Device Task Runtime、SOP Prompt Loader、Recovery Harness。
- 法律：`合同风险审查智能体`，优先 Contract Knowledge Base、Contract Workflow、Clause Memory、Permission Harness。
- 会计：`财务月结核验智能体`，优先 Ledger Knowledge Base、Reconciliation Workflow、Closing Memory、Posting Runtime。

场景候选必须同时保留 MiniClaw 底层机制锚点与真实领域 Artifact；不得只替换行业名词。


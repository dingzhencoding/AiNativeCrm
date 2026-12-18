# Combo Plans

这些方案是旧 R 点的候选池与风险提示，不是固定起点或固定条数配额。新流程必须先建立 Agent Project Model，再跨候选池按架构层、Artifact、证据、Ownership 和岗位相关性选择至少 4 条；不得直接复制整套方案。不要无理由堆叠多个同源点，否则面试追问面会过大。

## A. Beginner / Conservative

- Points: `R01 R03 R20 R22 R25`
- Use when: 用户项目经验较少、求稳，主要想要一个高质量、可防守的 Agent 工程项目。
- Risk: none（五个点全部是低风险点）。
- Fallback: none needed.

## B. Agent Execution Engine

- Points: `R02 R04 R05 R06 R23`
- Use when: 目标岗位是 AI Agent 架构、AI Infra 或 Agent 平台，且能讲清 Agent 执行引擎运行机制。
- Risk: `R04 R05 R06 R23` 都是中高风险。
- Fallback: replace `R04` with `R03`; replace `R05` with `R20`; replace `R06` with `R01`; replace `R23` with `R22`（终点全部是低风险点）。

## C. Multi-Channel IM Platform / Digital Employee

- Points: `R07 R08 R09 R10 R11`
- Use when: 目标是突出数字员工驻场、IM 集成、消息可靠投递与多账号管理。
- Risk: `R09` 是高风险，`R08 R10` 是中高风险。
- Fallback: replace `R09` with `R10`; 若仍讲不清再 replace with `R07`; replace `R08` with `R07`.
- Note: 渠道红线——微信仅 P2P、WhatsApp 为个人号逆向协议有封号风险、QQ 流式仅 C2C 私聊、Discord 流式默认关闭；简历 bullet 和面试口述都不能说「七渠道功能完全一致」，讲飞书三级流式降级时顺带说明差异反而是加分项。

## D. Data and Scheduling Engineering

- Points: `R19 R14 R09 R12 R27`
- Use when: 目标岗位是后端、平台工程、全栈架构，熟悉数据库演进、任务调度与权限隔离。
- Risk: `R09` 是高风险，`R14 R12` 是中高风险。
- Fallback: replace `R14` with `R19`; replace `R09` with `R19`; replace `R12` with `R21`（终点 `R19` 与 `R21` 均为中风险，可守住）。

## E. Frontend and Real-Time Experience

- Points: `R22 R23 R20 R24 R25`
- Use when: 目标岗位是前端、全栈、客户端工程，熟悉 React 与实时交互。
- Risk: `R23` 是中高风险。
- Fallback: 讲不清三端同步机制时 replace `R23` with `R22`.

## F. Capability Governance and Prompt Engineering

- Points: `R15 R16 R17 R02 R06`
- Use when: 目标是突出 Agent 人设工程、工具调用与 Skills/MCP/Plugins 能力治理。
- Risk: `R16` 是高风险，`R06` 是中高风险，`R17` 是中风险。
- Fallback: replace `R16` with `R15`; replace `R17` with `R15`; replace `R06` with `R01`.
- Note: Memory 只能写结构化存储 + FTS5 检索，平台没有 RAG/向量检索能力，不要写成 RAG。

## G. Enterprise Digital Employee (Full)

- Points: `R07 R14 R15 R12 R13`
- Use when: 目标岗位是企业 AI 应用、数字员工、Agent 平台，想展示完整数字员工交付能力。
- Risk: `R13` 是高风险，`R12 R14` 是中高风险。
- Fallback: replace `R13` with `R21`; replace `R12` with `R21`; replace `R14` with `R19`.
- **Downgrade positioning**: 一旦 `R13` 被换掉，项目定位里的「容器沙箱安全隔离」定语必须同步收束——改为由 `R21` 支撑的 HMAC 签名 Cookie 认证与会话安全，不得再承诺容器级隔离能力。

## H. Paid-Member Default

- Points: `R02 R07 R17 R15 R12`
- Use when: 用户不知道怎么选，想要一版既体现 Agent 平台完整度又不过度冒险。
- Risk: `R12` 是中高风险。
- Fallback: 讲不清 ACL 权限矩阵时 replace `R12` with `R21`.
- **Downgrade positioning**: 此时项目定位中的「ACL 多租户权限隔离」必须收束为「多用户工作区权限隔离」（由 `R02` 的 Workspace 文件系统隔离边界支撑），不得保留多租户授权矩阵的说法。

## I. Backend Reliability and Billing Engineering

- Points: `R09 R10 R18 R19 R23`
- Use when: 目标岗位是后端、基础架构、SRE 方向，想突出可靠性设计与可审计计费。
- Risk: `R09` 是高风险，`R10 R23` 是中高风险，`R18` 是中风险。
- Fallback: replace `R09` with `R19`; replace `R10` with `R19`; replace `R23` with `R22`; replace `R18` with `R19`（终点 `R19` 为中风险、`R22` 为低风险）。

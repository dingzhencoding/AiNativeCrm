# Craft Agents Technical Boundaries

- AgentBackend、ClaudeAgent 与 PiAgent 是多后端统一接口；单个抽象点不等于完整 Runtime。
- SessionToolContext 与 ServerBuilder 提供工具复用和统一接入框架，不等于项目内置财报、ERP、广告、知识检索或工单业务 Tool。
- Permission Mode 与 PreToolUse 是工具执行拦截；Prompt 中的规则不能替代这一边界。
- Workspace 是文件系统/工作目录级隔离，不是 SaaS 多租户数据库行级隔离。
- 原生 Messaging Gateway 只覆盖 Telegram、Lark/飞书、WhatsApp；钉钉、企业微信和 Slack 需要外部桥接，自研适配若无证据只能标记场景扩展。
- 事件流、契约和冒烟回归不自动证明 LLM-as-Judge、行业 Dataset、Benchmark 或 Evo 已实现。
- Electron IPC、WebSocket、UI 和分发只有直接承载 Agent 权限、工具事件、运行时控制或 Eval Trace 时才进入核心 Bullet。
- 外部论文和 Benchmark 数字只用于面试认知，不能冒充项目结果。

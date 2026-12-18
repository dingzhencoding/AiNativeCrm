# MiniClaw Technical Boundaries

- 生产容器入口是 `container/agent-runner/src/pi-index.ts`，执行引擎是 Pi Agent Runtime；旧 Claude 入口只作为历史回滚参考。
- 一个顶层 Agent 使用一个确定模型配置，不写成多供应商负载均衡。
- 基座 Memory 是结构化知识表与 FTS5，不是向量 RAG；行业向量知识层必须作为独立场景 Artifact 标状态。
- 原生渠道为飞书、Telegram、微信、QQ、钉钉、Discord、WhatsApp。微信不是企业微信；WhatsApp 有个人号协议风险；QQ 流式只覆盖 C2C；Discord 流式默认关闭；不声称覆盖 Slack。
- AGENTS/Prompt 是声明性工作规则，不是可执行 Workflow 引擎。
- Web 登录身份不是 Agent Runtime 身份；Docker 隔离不等于 Backend 授权。
- H/RT 源码点使用 source analysis 口径，不虚构 Wiki 页码；PS 点只用于源码深挖，不直接进入 Bullet。

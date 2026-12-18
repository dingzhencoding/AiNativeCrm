# Harness vs Runtime 边界映射（Miniclaw）

> 供 Scenario Alignment Path / Resume Mode 判断“这条能力属于 Harness 还是 Runtime”，并按岗位调整优先级。本文件的组件映射是 Skill 包内可用摘要；父目录的 `05-Miniclaw-Harness与Runtime要点扩充-付费版.md` 仅是可选深挖材料，不是正常生成的必需依赖。

## 边界定义

- **Agent Harness**：让模型成为 Agent 的一层。职责：Agent 循环、Prompt 装配与上下文管理、工具面披露与分发、消息/状态追踪、输出解析与重试、错误处理与终止条件、子代理编排。特征：**赋能（empower）**，产品逻辑所在，属于应用代码。
- **Agent Runtime**：Agent 行为实际发生并被治理的一层。职责：进程/会话隔离、沙箱执行、资源限制、网络出口管控、凭据注入与 broker、持久化状态与检查点、并发排队与水平扩展、执行层遥测审计。特征：**限制（limit/constrain）**，属于基础设施代码。

**不要混淆**：Harness 不是安全边界（它的职责是赋能不是设限）；Runtime 才是治理与隔离层。把两者压平成一层会导致"用 Harness 当安全边界"（限制产品潜力）或"以为 Runtime 决定 Agent 行为"（其实它只限制容量）。

## Miniclaw 归属映射

| 组件 | 归属 | 依据 |
| --- | --- | --- |
| 四段 Prompt / PromptPlan / 上下文预算 | Harness | 决定模型看到什么 |
| Skills/MCP/Plugins 六层解析（工具披露） | Harness | 决定模型能用什么 |
| 容器内 Pi 执行循环（pi-index.ts） | Harness | Agent Loop 本体 |
| Steering 注入 / 暖会话跟发 | Harness | 运行中交互 |
| Turn 结果协调 / 终止分类 | Harness | 输出解析与重试 |
| 历史修剪 / 上下文卫生 | Harness | 确定性状态补偿 |
| 子代理编排（pi-subagents 适配） | Harness | 子代理协调 |
| provider-fallback 限流降级 | Harness | 错误处理与恢复 |
| sdk-query 无工具辅助查询 | Harness | 模型能力的外延 |
| stdin/stdout/IPC 三条通道 | **边界** | 两个世界的物理接缝 |
| 容器编排 / mount-security / entrypoint 降权 | Runtime | 沙箱隔离 |
| 隔离任务 run 目录与完成标记 | Runtime | 持久化状态与可信握手 |
| 密钥 broker（AES-GCM / env 注入） | Runtime | 凭据注入 |
| 容量准入 / 派生超时 / OOM 自愈 | Runtime | 资源限制 |
| Host/Container 双模式抽象 | Runtime | 执行载体治理 |
| GroupQueue 串行队列 | Runtime | 并发排队 |
| 四账本可靠性状态机 / 定时任务物化 | Runtime | 持久化与检查点 |
| 计费配额闸门 / 配置分层 / 备份恢复 | Runtime | 运维治理 |

## 轨道选择启发式

- 用户目标为 **AI 应用 / Agent 架构 / Agent 工程师** → 优先 Harness、Tool Calling 与 Context Engineering Artifact。
- 用户有**后端/平台/infra 基础**，目标 **Agent 平台 / 基础设施 / SaaS 工程** → 提高 Runtime、隔离、资源和恢复 Artifact 的优先级。
- 用户目标不明 → 先做 Agent Project Model 与 Coverage Check，不套固定 H/R/RT 数量。
- **同源去重红线**：H01↔R15、RT01/RT03↔R13、RT04/RT05↔R06 同源不同面，同一份简历同源对最多出现一个。
- **证据口径红线**：H/RT 点部分证据来自源码直读（源码包）而非 wiki 页；面试深挖时如实说“基于源码分析”。SDK 内部机制另有 PS 系列（`references/pi-sdk-harness.md`，证据为本机 pi-coding-agent 0.84.2 dist+docs 直读，与本项目依赖一致），PS 点不进 bullet，仅作纵深弹药。

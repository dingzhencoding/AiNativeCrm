# 场景到源码路由

场景路由只决定“问什么”和“追问哪里”，不改变 MiniClaw 的基座源码事实。先读取 `assets/source-manifest.json`，再按下表选择最小源码集合；不要为一个场景加载整份 ZIP。

| 场景 | 业务问题与 Failure Mode | 首选源码入口 | 需要补充的 QA 角度 |
| --- | --- | --- | --- |
| 非场景化 Agent 平台 | 多租户、执行隔离、消息可靠性 | `container/agent-runner/src/pi-index.ts`、`src/container-runner.ts`、`src/channel-turn-runtime.ts` | 分层边界、Runner 生命周期、IPC、恢复 |
| 金融 Research Agent | 来源时点、口径冲突、证据链断裂 | `container/agent-runner/src/mcp-tools.ts`、`src/workspace-memory-runtime.ts`、`src/memory-service.ts` | Claim→Evidence、只读工具、时间戳、反向证据；不要声称已有金融连接器 |
| 电商经营决策 Agent | 价格/库存/广告异常、促销误判、处置重复 | `container/agent-runner/src/prompt-plan.ts`、`src/channel-reliability-store.ts`、`src/channel-outbox-delivery.ts` | Monitor→Detect→Investigate→Decide→Act、审批、幂等；不要声称已有价格抓取系统 |
| 工业运维 Agent | 设备/质量异常、SOP 漏执行、告警风暴 | `container/agent-runner/src/runtime/pi/pi-runner.ts`、`src/channel-turn-registry.ts`、`src/memory-service.ts` | 任务编排、故障恢复、知识回溯、操作边界；场景 Artifact 与基座实现分开 |

每个路由至少选一个 Agent Core 实现点、一个状态/安全点和一个测试或契约点。场景没有对应源码时，只生成“设计追问”和明确的方案边界。

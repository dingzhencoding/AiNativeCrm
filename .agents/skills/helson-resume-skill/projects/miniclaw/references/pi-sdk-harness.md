# Pi Agent SDK Harness 底层要点（Miniclaw 版）

> **定位**：Miniclaw 构建在 Pi Agent SDK（`@earendil-works/pi-coding-agent` **0.84.2**）之上。**用了 SDK 不等于 Harness 消失——Harness 下沉到了 SDK 层**。本文件把 SDK 内部封装的 Harness 职责抽取为 PS 系列（Pi-SDK Harness）要点，作为 Miniclaw 学员的 SDK 纵深弹药。
>
> **证据等级（最高）**：本机安装的 pi-coding-agent 版本恰为 **0.84.2**，与 Miniclaw `package.json` 依赖完全一致。以下全部要点基于该版本 `dist/` 类型声明与官方 `docs/`（sdk.md / compaction.md / sessions.md / extensions.md）直读，可精确到接口签名与公式。
>
> **⚠️ 简历红线（本系列最关键规则）**：PS 点描述的是**第三方 SDK 的内部实现**，不是"我们写的代码"。因此：
> 1. **PS 点默认不单独进简历 bullet**——简历里写"我实现了自动压缩"是造假。
> 2. PS 点的正确用法有两个：**(a) 追问纵深弹药**——当 bullet 写了"基于 Pi Agent Runtime"时，面试官追问"SDK 的 loop/压缩/队列是怎么做的？"，PS 点就是答案；**(b) 选型判断力证明**——回答"为什么用 Pi SDK 而不是 LangChain/自研 loop"时的技术依据。
> 3. 只有当 Miniclaw **在 SDK 能力之上做了自己的集成/扩展**时，才能把"SDK 能力 + 我们的集成"合并成一条 bullet（例：H02 steering 注入 = SDK steer 队列 + 我们的 IPC 跟发；H01 预算熔断 = SDK compaction + 我们的三层防线）。
> 4. 口径模板："我们基于 Pi Agent Runtime 的 X 能力，在其上做了 Y 集成/约束"——SDK 是主语的一部分，不是被隐藏的脚手架。

## PS 系列要点

## PS01 AgentSession：SDK 层 Harness 的外壳与事件流

- **SDK 做了什么**：`createAgentSession()` 返回的 `AgentSession` 是单会话 Harness 外壳，统一管理 Agent 生命周期、消息历史、模型状态、压缩与事件流。事件类型学覆盖三层粒度：消息级（`message_start/end`、`message_update` 含 text_delta/thinking_delta）、工具级（`tool_execution_start/update/end` 带 isError）、回合级（`turn_start/end`、`agent_start/end`），外加会话级（`queue_update`、`compaction_start/end`、`auto_retry_start/end`、`summarization_retry_*`）。
- **核心循环在更底层**：真正的 LLM 循环在 `@earendil-works/pi-agent-core` 的 `Agent` 类，`session.agent.state` 暴露 messages/model/thinkingLevel/systemPrompt/tools 五元状态，`waitForIdle()` 供外部等齐。
- **Miniclaw 怎么消费**：容器内 Runner（pi-index.ts）订阅 AgentSession 事件流，转化为 Miniclaw 的 StreamEvent 三端契约（R23/H05）——SDK 事件 → StreamEvent 的映射层就是 Miniclaw 自己写的 Harness 粘合。Turn 终止分类（H05）的 finalizationReason 正是从 SDK 事件流收口推导的。
- **面试要讲**：为什么事件要分消息/工具/回合/会话四级（UI 渲染粒度不同）；`message_update` 的 delta 流如何驱动 IM 端流式卡片；turn 与 agent 生命周期的边界。

## PS02 两级消息队列：steer 与 followUp 的语义分界

- **SDK 做了什么**：流式进行中调用 `prompt()` 必须显式声明 `streamingBehavior: "steer" | "followUp"`，否则抛错——SDK 用类型系统强制人机交互决策。`steer()` 打断式注入（当前 assistant 回合的 tool call 结束后即送达），`followUp()` 等待式投递（Agent 完全停止后才送）。两者各有 `all | one-at-a-time` 投递模式，`queue_update` 事件实时广播队列状态；`preflightResult` 回调在 prompt 被接受/拒绝时触发；扩展命令（`/xxx`）可即时执行但不可排队。
- **Miniclaw 怎么消费**：H02 的 steering 注入正是消费此队列——IPC 跟发消息按 steer 语义注入运行中的 SDK 流，并把 `queue_update` 的排队状态回传 IM 端（"queued: N steer / M follow-up"）。Miniclaw 的 GroupQueue（R10）管**跨会话串行**，SDK 队列管**会话内注入**，两级队列语义不混淆。
- **面试要讲**：steer 为什么选在"tool call 结束后"注入而不是立即中断（保持工具执行的原子性）；one-at-a-time 模式防什么（消息风暴下的顺序性）；preflight 拒绝与接受后失败的区分（前者 prompt() 直接返回 false，后者走事件流）。

## PS03 自动压缩 Compaction：触发公式与 cut-point 算法

- **SDK 做了什么**：触发条件是显式不等式 `contextTokens > contextWindow - reserveTokens`（reserveTokens 默认 16384，为响应留余量）。压缩算法四步：从最新消息回走累计 token 估计直到 `keepRecentTokens`（默认 20k）确定 cut point → 收集上一保留边界到 cut point 的消息 → 调 LLM 生成结构化摘要（携带上一轮摘要做迭代上下文）→ 追加 `CompactionEntry`（含 summary 与 `firstKeptEntryId`），下次请求用"摘要 + firstKeptEntryId 起的消息"重建上下文。细节亮点：压缩请求使用**独立 routing session ID**，且在供应商支持时**禁写 prompt cache**（一次性请求缓存无意义）。另有 branch summarization 双机制服务分支切换，与压缩共用结构化摘要格式并累计追踪文件操作。
- **Miniclaw 怎么消费**：H01 的三层预算防线中，"运行中自动压缩百分比策略 50-90 区间"就是对 SDK 压缩阈值的项目级调优；SDK 压缩是第三道防线的执行器。SDK init 后的 getContextUsage 启动评估也是消费 SDK 暴露的上下文用量接口（SDKControlGetContextUsageResponse）。
- **面试要讲**：为什么 reserveTokens 要从窗口扣除而不是用满（响应 token 与压缩触发的竞态）；cut point 为什么回走而不是前走（保最近上下文的完整性）；firstKeptEntryId 如何让旧条目可安全丢弃；禁写 prompt cache 省的是什么。
- **证据**：SDK `docs/compaction.md`（含完整算法描述与源文件索引）、`dist/core/compaction/`

## PS04 自动重试与摘要重试：SDK 层错误恢复

- **SDK 做了什么**：事件族 `auto_retry_start/end` 与 `summarization_retry_scheduled/attempt_start/finished` 表明 SDK 内建两类恢复：普通请求失败的自动重试，以及上下文超限时的"摘要化后重试"（先压缩再重发）。会话层维护 `_retryAbortController` 使重试可被 abort 打断。
- **Miniclaw 怎么消费**：provider 限流降级（H07）在 SDK 自动重试之上叠加项目级的限流分类与暖会话保活——SDK 管"单次会话内重试"，Miniclaw 管"重试期间会话状态不跨 provider 迁移"与跨会话配额。
- **面试要讲**：summarization retry 与直接报错给上层的取舍；重试风暴防护的分层（SDK 会话内 vs Miniclaw 平台层配额与队列退避）。

## PS05 System Prompt 构建：buildSystemPrompt 与上下文注入

- **SDK 做了什么**：`buildSystemPrompt(options)` 是 SDK 的 Prompt 装配器：默认工具说明（read/bash/edit/write 可裁剪）+ guideline bullets + `appendSystemPrompt` 追加段 + contextFiles（AGENTS.md 等预载上下文）+ skills 注入。完整替换走 `ResourceLoader` 的 `systemPromptOverride`。
- **Miniclaw 怎么消费**：R15 四段 Prompt 体系经 PromptPlan 在 SDK 装配前完成块序组织与双层哈希审计——SDK 装配器管拼接格式与工具说明，Miniclaw 管块序/预算/审计的分层分工。
- **面试要讲**：四段资产（IDENTITY/SOUL/AGENTS/TOOLS）如何映射进 SDK 装配器的输入；为什么审计哈希在进 SDK 之前算（"所见即所用"要在装配前锁定）。

## PS06 ResourceLoader：资源双源发现机制

- **SDK 做了什么**：`DefaultResourceLoader` 统一发现五类资源——extensions、skills、prompt templates、themes、context files——按**项目级**（`.pi/extensions/`、`.pi/skills/`、`.agents/skills/` 沿祖先目录上溯到 git 根）与**全局级**（`~/.pi/agent/` 下对应目录）双源加载；`AGENTS.md` 从 cwd 向上走查。cwd 管项目源，agentDir 管全局源与 settings/models/credentials/sessions。
- **Miniclaw 怎么消费**：R16 的六层 Skills 优先级解析是 SDK 双源发现之上的**项目级扩展**（增加 host/project/managed/workspace/plugin 层与整清单 SHA-256 内容指纹）；sdk-query（H08）用 `DefaultResourceLoader` 显式构造隔离会话。
- **面试要讲**：SDK 双源与 Miniclaw 六层的映射关系（SDK 的两级是六层的子集，Miniclaw 把"来源"从 2 维扩到 6 维并加内容寻址）；为什么发现要沿 git 根上溯。

## PS07 工具系统：内置工具、自定义工具与裁剪

- **SDK 做了什么**：内置 7 工具（read/bash/edit/write/grep/find/ls，默认启用前 4）；`defineTool()` 定义自定义工具（TypeBox 参数 schema、execute 返回 content+details）；`tools` 白名单、`excludeTools` 黑名单、`noTools: "all"/"builtin"` 三级裁剪；自定义 cwd 时工具按目录实例化；edit 工具返回 `details.diff`（TUI 用）与 `details.patch`（标准 unified patch，SDK 消费用）双格式。
- **Miniclaw 怎么消费**：H03 的 MCP 动态工具面经 `customTools` 通道注入并受 `tools` 白名单约束；Workspace Memory 等平台能力以一次性 HMAC 能力签名的自定义工具形式注册（workspace-memory-ipc）。
- **面试要讲**：白名单与黑名单的叠加语义（excludeTools 在 allowlist 之后生效）；为什么平台能力要做成 custom tool 而不是 prompt 描述（签名校验在工具执行时刻生效）。

## PS08 会话树持久化：JSONL 树结构与运行时替换

- **SDK 做了什么**：会话以 JSONL 持久化，条目带 `id/parentId` 构成**树**而非线性列表——支持原地分支与 `navigateTree` 树内导航（可带摘要/自定义指令/标签）。会话替换（new/resume/fork/clone/import）不在 session 上做，而在 `AgentSessionRuntime` 层做——因为替换会话需要重建 cwd 绑定的运行时服务。关键陷阱（SDK 文档明示）：事件订阅绑定具体 session 实例，**替换后必须重新 subscribe**，扩展需重新 `bindExtensions`。
- **Miniclaw 怎么消费**：session-files/conversation-history 管理 SDK 会话文件；暖 Runner 复用会话（R06/H02）正是"不触发会话替换、只做流内注入"的设计——绕开了订阅失效陷阱。
- **面试要讲**：为什么暖 Runner 要避免走 AgentSessionRuntime 替换路径（重订阅+服务重建的成本与竞态）；树结构对 fork 的意义（不复制数据、共享前缀）。

## PS09 ModelRuntime：模型注册表与目录治理

- **SDK 做了什么**：`ModelRuntime.create()` 恢复本地缓存的模型目录（默认不联网刷新）；联网刷新需显式 opt-in 且受 `modelRefreshTimeoutMs` 约束；**每 provider 刷新节流 4 小时**；`PI_OFFLINE` 全局禁网；`getAvailable()` 只返回凭据有效的模型；自定义模型走 `models.json`；thinkingLevel 七档（off→max）。
- **Miniclaw 怎么消费**：provider-runtime（H07 关联）在 ModelRuntime 之上解析 endpoint kind 权威标记与 query 时刻模型切换——暖 Runner 换档不换进程就是消费 `resolveClaudeQueryModelRuntime` 叠加 SDK 注册表。
- **面试要讲**：为什么目录缓存默认不联网（启动确定性）；4 小时节流防什么；getAvailable 的凭据过滤把"配置了"和"能用"分开。

## PS10 扩展系统与子代理：事件总线 RPC

- **SDK 做了什么**：extensions 由 ResourceLoader 加载，通过 `pi.registerTool()`/`pi.sendMessage()` 等宿主 API 注入工具与消息，扩展命令即时执行不受队列约束。子代理能力以 **pi-subagents 扩展**提供，走**事件总线 RPC**——调用方不 import 扩展内部类，只依赖公开事件契约。
- **Miniclaw 怎么消费**：H04 的适配器正是对这一契约的消费典范（SubAgentSpec/SubAgentResult 结构化类型 + 事件总线 RPC，第三方包可整体替换而不动产品运行时契约）。
- **面试要讲**：为什么事件总线 RPC 优于直接 import（升级/替换成本）；子代理结果如何经事件流合并回主对话并进入 StreamEvent 契约。

## PS 系列使用规则

1. **PS 点不单独进 bullet**（红线见文件头）。进 bullet 的唯一形态是"SDK 能力 + Miniclaw 集成"合并句式，且项目侧贡献必须具体（队列调优/预算防线/契约封装/适配器）。
2. **PS 点的面试定位是纵深与选型**：被问"SDK 的 harness 怎么实现""为什么选 Pi 不自研"时，PS01–PS10 就是弹药库。若无法复述 PS02/PS03 的机制，bullet 里的"基于 Pi Agent Runtime"保持一句话带过，不主动展开。
3. **版本口径**：本文件全部证据基于 0.84.2（与 Miniclaw 依赖一致），引用接口签名时注明"基于 0.84.2 dist 类型声明"。
4. **与 H/RT 系列的关系**：PS 是 H 的**地基**（H01↔PS03/PS05、H02↔PS02、H03↔PS07、H04↔PS10、H05↔PS01、H07↔PS04、H08↔PS06）；同一场面试里 H 点讲项目贡献、PS 点讲底层机制，形成"上下一体"的叙事纵深。
5. **Runtime 分工的好答案**：SDK 只管 Harness 不管强治理（沙箱/资源限制/账本都不在 SDK 内）——这正是 Miniclaw RT 系列存在的理由，"为什么项目要做 Runtime 层"的面试答案即此。

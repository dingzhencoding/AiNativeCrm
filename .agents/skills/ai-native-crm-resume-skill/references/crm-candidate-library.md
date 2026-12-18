# CRM 简历要点库

当前 59 个稳定候选，分别面向纯 Agent 与 AI 全栈。JSON 是权威数据，本页由 scripts/render_candidate_library.py 生成。

每项包含场景问题、设计取舍、机制、可核验结果、项目级 STAR 示例与源码追问。要点库先于简历，正文按岗位、篇幅及确认贡献选择；库的丰富程度不决定成稿条数。

外置开源接入保留 Pi Agent Core、Mem0、WeKnora、Langfuse 的名称与职责，CRM 的适配与状态权威单独说明。技术事实不等于个人贡献或生产验收。

[开源服务职责](open-source-integrations.md) · [CodeWiki 挖掘方法](codewiki-enrichment.md) · [STAR 写法](star-bullet-writing.md)

## 数据层：5 个候选

### AG08 · 外置 Mem0 排序与 SQL 确认事实的可降级读取

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：跨境销售需要延续客户偏好，但外部记忆服务关闭或失败不能让已有确认事实被判不存在。

**决策与取舍**：将 Mem0 OSS REST 作为可选排序投影，CRM SQL 持有确认事实权威。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：先读取组织/联系人范围内 SQL 事实；远端只匹配 owned external_id、opaque user_id、receipt metadata 和内容 hash；重查联系人隐私与当前 SQL 内容；输出 providerStatus、coverage、readLimit。

**工程结果**：外部服务关闭/故障仍返回本地确认事实；读取覆盖独立于 provider 连通状态。

**开源接入**：Mem0

**项目级 STAR 示例**

- **客户记忆与可降级读取**：为销售跨会话延续客户偏好，将外置 Mem0 限定为确认事实的排序投影；读取先取 SQL，远端命中核对所属标识与内容哈希后仅调整本地顺序，返回前重验隐私资格并标明覆盖。Mem0 停用或不可用时保留本地事实，避免把平台状态误写成客户事实不存在。

**使用边界**：不宣称自动 LLM 记忆提取已验收；客户偏好不能升级成公司折扣或报价政策
读取上限50、返回上限10是配置边界，不是完整读取所有事实；不自动抽取全部聊天；Mem0 user_id 不是 ACL；infer:false 仍可能发生 embedding 成本。

**源码证据**：E30 `lib/ai/integrations/mem0.ts`；E29 `lib/agent-engine/agent/customer-memory.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**CodeWiki 导航**：15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md

**独立价值**：增强既有候选的具体接线与边界，不新增同义候选；与相关主候选选其一或以面试层递进。

相邻候选：AR04、AG12；合并或替换时避免重复同一故事。

**面试追问**

- 为什么返回 Mem0 文本前还要回查 SQL？
- 远程删除状态不确定时如何对外表示？

### AG09 · 本地 RAG 与外部 Wiki 的不同证据版本

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：产品材料重索引或外部 Wiki 改版后，历史引用不能误指向最新内容。

**决策与取舍**：分别保持本地 chunk 索引版本和外部 observed manifest，不以统一最新指针代替观察版本。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：本地读取 chunk.kb_version_id、position、content_hash；工具把 provider 与 revision_kind 带入证据；WeKnora 以页面/源文档 manifest hash 标识回执。

**工程结果**：回答可区分 local_pgvector/index_version 与 weknora/immutable_observation_manifest 的依据。

**开源接入**：WeKnora

**项目级 STAR 示例**

- **检索证据与观察版本**：针对产品材料持续更新，分别保留本地检索片段的索引版本与内容哈希、外置 WeKnora 页面的观察清单哈希，并在统一证据中区分 provider 和版本类型；引用定位到本次观察的内容，避免把检索后的最新指针当作历史依据。

**使用边界**：有引用不等于所有自然语言结论已被证据证明；不捏造检索准确率或转化率
两种版本不是同一实体；raw score 不跨引擎比较；manifest 不是每份原文全文快照，也不保证每句自然语言被证明。

**源码证据**：E31 `lib/ai/knowledge/busca.ts`；E32 `lib/ai/knowledge/evidence.ts`；E76 `lib/mcp/tools/evolucao.ts`；E33 `lib/ai/integrations/weknora.ts`

**CodeWiki 导航**：17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md

**独立价值**：增强既有候选的具体接线与边界，不新增同义候选；与相关主候选选其一或以面试层递进。

相邻候选：AG10、AR04；合并或替换时避免重复同一故事。

**面试追问**

- 为什么不能拿 source.active_version 生成引用？
- 没有命中与低于阈值有什么区别？

### AG10 · 外置 WeKnora Wiki 的双重授权与当前来源复核

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：公司知识是派生材料，来源撤回或混合 ACL 可能让销售继续引用失效或越权信息。

**决策与取舍**：CRM 只消费 WeKnora 已发布 Wiki，按整 KB 组织可见契约授权，并重验派生来源。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：服务端 KB allow-list 与 Agent 授权 sourceIds 双重限定；读真实页面与 completed/enabled 原文；校验原文不晚于页面并二次回读；保存 append-only page/manifest；证据展示复验当前页面与来源。

**工程结果**：失效、撤回、版本变化或无法核验的 Wiki 证据被省略，而不是从历史正文恢复授权。

**开源接入**：WeKnora

**项目级 STAR 示例**

- **公司 Wiki 与可撤回证据**：接入外置 WeKnora 的只读 Wiki 搜索与页面接口，按服务端 KB 白名单和 Agent 授权资料范围核对已发布页面、原文状态及更新时间，记录页面版本和来源清单；重新查看证据时复验当前资料，隐藏撤回或改版材料，使产品依据与商业批准保持各自边界。

**使用边界**：未证明自动生成/发布全闭环；Wiki 硬生成预算及完整发布审批尚未验收
不是重建 WeKnora/自动上传/自动生成发布系统；外部 KB 必须统一组织可见，事后过滤 citation 无法消除泄露；派生知识不构成报价/交期批准；生成页数/硬预算未验收。

**源码证据**：E33 `lib/ai/integrations/weknora.ts`；E55 `lib/ai/integrations/config.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`；E76 `lib/mcp/tools/evolucao.ts`

**CodeWiki 导航**：17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md

**独立价值**：增强既有候选的具体接线与边界，不新增同义候选；与相关主候选选其一或以面试层递进。

相邻候选：AR04、AG09；合并或替换时避免重复同一故事。

**面试追问**

- 已 published 的知识为什么不能视为批准报价？
- 混合 ACL 的 KB 为何不能直接当统一组织材料？

### DL01 · CRM MCP 数据与工具契约

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：客户档案、商机和知识分散在不同工具，模型调用易遗漏组织范围或参数约束

**决策与取舍**：复用 MCP 与 Agent runtime 的领域 handler，让身份授权和工具返回受统一契约约束。复用 MCP 与 Agent runtime 的领域 handler，让身份授权和工具返回受统一契约约束，以增加显式契约与检查换取可审查性

**实现机制**：Streamable HTTP 按请求装配 MCP Server；Zod 参数 Schema、Scope/Role 校验；运行时共享 handler 与审计，按已发布工具清单装配受限 Token

**工程结果**：形成可授权、可审计的 CRM 工具入口，避免外部 MCP 与内部 Agent 各自维护一套领域逻辑

**项目级 STAR 示例**

- **CRM MCP 数据与工具契约**：针对客户档案、商机和知识分散在不同工具，模型调用易遗漏组织范围或参数约束，复用 MCP 与 Agent runtime 的领域 handler，让身份授权和工具返回受统一契约约束，基于Streamable HTTP 按请求装配 MCP Server；Zod 参数 Schema、Scope/Role 校验；运行时共享 handler 与审计，按已发布工具清单装配受限 Token，形成可授权、可审计的 CRM 工具入口，避免外部 MCP 与内部 Agent 各自维护一套领域逻辑。

**使用边界**：仅核实 MCP 与共享 handler；未核实 Agent 数据 CLI；不证明每个 handler 所有资源均已完整验收

**源码证据**：E58 `app/api/mcp/route.ts`；E59 `lib/mcp/server.ts`；E60 `lib/mcp/auth.ts`；E61 `lib/ai/runtime/tools.ts`；E56 `lib/agent-engine/edge/crm/mcp-tools.ts`

相邻候选：AG09、AG10、BA02；合并或替换时避免重复同一故事。

**面试追问**

- 复用 MCP 与 Agent runtime 的领域 handler，让身份授权和工具返回受统一契约约束 的关键取舍是什么？
- 如何证明 形成可授权、可审计的 CRM 工具入口，避免外部 MCP 与内部 Agent 各自维护一套领域逻辑，哪些失败仍需验收？

### DL02 · 组织级 Embedding 凭据与索引查询契约

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：销售在界面配置组织凭据后，知识索引仍可能仅读安装变量而静默失效；索引与查询向量不一致会影响召回

**决策与取舍**：让索引与查询解析可信组织的有效凭据并暴露来源，共享默认向量模型及维度契约。让索引与查询解析可信组织的有效凭据并暴露来源，共享默认向量模型及维度契约

**实现机制**：依用途绑定、组织已验证 OpenAI 凭据、安装网关、安装凭据依序解析；索引按文档复用解析，缺配置保留可见状态与 retry；查询携带组织并使用相同默认模型，调用校验向量维度

**工程结果**：界面配置进入索引与查询路径；缺配置不被永久消费为成功，维度失配明确报错

**开源接入**：Vercel AI SDK、Supabase

**项目级 STAR 示例**

- **Embedding 凭据与知识索引契约**：针对组织在界面录入凭据后知识索引仍可能静默失效的问题，将索引和查询统一到组织级凭据解析，按用途绑定、组织凭据与安装配置逐级选择并返回来源；索引按文档复用解析结果，缺配置保留可见状态与重试，向量调用校验维度，让配置、后台索引与检索形成可检查的一致契约。

**使用边界**：本轮未调用真实 Embedding 或运行索引；维度是契约值而非效果指标；embedText 有显式 model 覆盖入口，维度校验不能无条件证明语义模型相同；重试不等于索引完成

**源码证据**：E72 `lib/ai/embeddings/chave.ts`；E73 `lib/ai/embed.ts`；E74 `workers/rag-indexer.ts`；E31 `lib/ai/knowledge/busca.ts`

**CodeWiki 导航**：3-wai-bu-fu-wu-jie-ru-supabase-redis-waha-mo-xing-yu-qian-ru.md、17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md

**独立价值**：不同于 DL01 的工具契约与 AG09 的引用版本，本项证明知识生产和查询的配置契约与可见失败。

相邻候选：AG09、DL01；合并或替换时避免重复同一故事。

**面试追问**

- 为什么界面有凭据而索引不动？
- 缺凭据为何是 retry 而非 skipped？
- 维度校验能否证明语义模型相同？

## Harness 层：33 个候选

### AR01 · Pi 执行内核、业务 Harness 与持久 Worker 分层

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：CRM Agent 既要驱动模型工具循环，又要服从业务权限和进程外的任务生命周期

**决策与取舍**：划分模型执行、业务治理与作业运行三层职责。复用 Pi Agent loop，CRM 保留业务治理；增加状态/接口边界换取权限和恢复的可审查性

**实现机制**：Pi 管模型/工具循环；业务 Harness 组织作用域、工具效果和结果；SQL Worker 领取、租约、重试与恢复

**工程结果**：模型调用逻辑不再等同于完整业务任务，状态与权限可以独立审查

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **Pi 执行内核、业务 Harness 与持久 Worker 分层**：将 CRM Agent 拆分为 Pi 执行内核、业务 Harness 与持久 Worker 三层：Pi 驱动模型和工具循环，Harness 约束客户作用域、工具效果与结果提交，Worker 管理队列和租约，使模型推理、业务授权与任务恢复各有明确边界。

**使用边界**：分层代码已存在；普通 Workbench 外发生产者仍未接通，不意味着所有执行/恢复路径完整验收

**源码证据**：E19 `lib/agent-runtime/pi/runtime.ts`；E20 `lib/agent-engine/edge/llm/run-model-call.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E23 `lib/ai/agents/run-resumed-workbench-turn.ts`；E11 `lib/agent-engine/queue/queue.ts`；E13 `lib/ai/agents/workbench-job-lease.ts`；E27 `lib/ai/agents/tool-effects.ts`

相邻候选：AG01、AG02、AG05、BE02、BE03；合并或替换时避免重复同一故事。

**面试追问**

- Pi 停止返回后，为什么业务任务可能仍未完成？
- Harness 和 durable Worker 各拥有哪类状态？
- 替换模型 provider 时哪些层不应变化？

### AR02 · 取消、晚到结果与未知写入的故障语义

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：商机长任务写完 CRM 后崩溃，提案仍 pending；取消后旧模型也可能继续返回。

**决策与取舍**：将未知副作用单列为对账状态，不直接重放；分别处理取消传播与终态更新。。SQL 队列状态更新可用条件和事务约束；Workbench 关键副作用另做租约前置检查，但检查与部分写入尚未原子化，不能升级为所有业务提交的强 fencing

**实现机制**：800ms 轮询取消并传 AbortSignal；副作用前检查队列 worker/acquired_at 和 Run/Mission 状态；指定收尾仅更新 queued/running；pending crm_update_lead 恢复记录 write_may_have_completed/reconciliation_required 并转 partial。

**工程结果**：持久状态可定位取消、待确认和未知写入；该收尾不将 cancelled 改回 completed，未知自动写不在恢复分支直接重做。

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **取消、晚到结果与未知写入的故障语义**：针对长任务崩溃和取消后的晚到结果，在副作用前检查租约并为收尾更新附状态条件；将可能已完成但未记账的业务写入标为对账状态，恢复时转 partial 并保留原因，避免直接重放未知副作用。

**使用边界**：普通 Workbench 未传客户 lane；其租约检查与部分 Run 写入是分开请求，存在检查后状态变化窗口，不保证全部状态写入都有事务内 CAS/fence；外部 exactly-once、撤回已发请求和严格 provider 预算均不成立
协作式取消不能撤回已发请求；租约检查与部分写入分离，不是全局原子 fencing 或外部 exactly-once；普通 Workbench 外发尚未闭合。

**源码证据**：E11 `lib/agent-engine/queue/queue.ts`；E12 `lib/agent-engine/queue/claim.ts`；E13 `lib/ai/agents/workbench-job-lease.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E23 `lib/ai/agents/run-resumed-workbench-turn.ts`

**CodeWiki 导航**：13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md

**独立价值**：增强 AR02 故障分支；AG02 的持久 Run/phase 是支撑，不新增同义生命周期候选。

相邻候选：AG02、BE02、BE03、AG04、AR01、AG05；合并或替换时避免重复同一故事。

**面试追问**

- pending 自动写为何不能重做？
- 取消信号能否撤回远程副作用？
- 租约检查与事务内 fencing 有何区别？

### AR03 · 带来源版本的协作证据与可解释冲突

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：多专家读取到不同 CRM 字段或不同版知识材料，文本拼接会掩盖分歧。

**决策与取舍**：比较成功工具观察的字段值和来源版本，保留 child partial，不将多份文本直接合成事实。。以只读专家牺牲独立自治写入，缩小并发副作用面；汇总方必须处理冲突，不能自动认为多数意见正确

**实现机制**：提取 subject/resource/id/field/valueHash/revision；规范化 hash 比较字段，来源 revision 捕捉 chunk ID 变化后的版本冲突；不同段落可互补。专家工具限定 read，共享工具配额；指定 child 完成条件含 execution_attempt_id。

**工程结果**：父流程能够定位字段/版本分歧和局部失败，而非仅选择最流畅答案。

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **带来源版本的协作证据与可解释冲突**：为商机评审建立结构化证据契约，用字段值 hash 和来源 revision 区分事实冲突、知识版本变化与互补片段；汇总保留 child partial 和冲突位置，专家只读、父流程承接受控动作，避免多份答案成为未经核实的统一结论。

**使用边界**：父流程受控写入只指此 Agent 协作拓扑，不是整个 CRM 的全局单写者；普通 Workbench 外发未闭合，严格跨子运行预算未证明；历史多 Agent partial/needs_review
parent_only 仅协作拓扑，不是全 CRM 单写者；attempt 条件未覆盖全部 runtime_state/业务写；hash claims 不证明所有文本已匿名化。

**源码证据**：E24 `lib/ai/agents/collaboration-runtime.ts`；E25 `lib/ai/agents/workbench-collaboration.ts`；E27 `lib/ai/agents/tool-effects.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`；E88 `lib/ai/agents/evidence-claims.ts`

**CodeWiki 导航**：14-duo-zhi-neng-ti-xie-zuo-zhu-guan-bing-xing-diao-du-zhuan-zhi-zhi-xing-zu-yue-yu-ping-ce-zheng-ju.md、17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md

**独立价值**：增强 AR03；AG09 负责检索版本，此项负责跨专家比较，不新建多 Agent 同义点。

相邻候选：AG03、AG05、AG09、AG12；合并或替换时避免重复同一故事。

**面试追问**

- 同 source 不同 chunk 一定冲突吗？
- 为什么 hash 与 revision 都要比较？
- attempt_id 保护哪些写入？

### AR04 · 上下文权威、外置记忆与时序边界

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：跨会话客户调查同时读取公司政策、确认事实、服务快照和最新客户消息，来源权威及时间边界不能混同

**决策与取舍**：将政策、事实、派生知识与服务状态分层装配，声明旧快照与当前消息的相对时序。让 SQL 与发布记录持有事实权威，外部语义服务提供检索辅助；上下文组装更复杂，但来源与失效范围可检查

**实现机制**：既有组织发布政策与服务 checkpoint 层不改；SQL 保存人工确认事实，Mem0 做受核对排序；WeKnora 只提供已发布且原文可核验的派生公司知识。；ritualBlocks 声明 checkpoint 写于当前消息之前，矛盾时历史优先；仅 email=null 提醒先查历史；buildOpeningMessage 单列当前消息，可使用 job 的 currentInboundText，并区分客户文本与系统配置。

**工程结果**：外部服务缺失不隐藏 SQL 确认事实，当前消息与旧快照的适用关系显式化，客户偏好与 Wiki 不自动成为商业授权

**开源接入**：Mem0、WeKnora、Pi Agent Core

**项目级 STAR 示例**

- **上下文权威与记忆边界**：为跨会话客户调查分层装配政策、确认事实和服务状态，以 SQL 保存确认事实，Mem0 只排序已核对记录，WeKnora 只提供获准公司材料；checkpoint 声明早于当前消息，对档案未确认邮箱提示先核对聊天，将背景来源与时序显式化，避免旧摘要或派生知识替代当前事实及商业授权。

**使用边界**：不证明自动长期记忆抽取；WeKnora 生成硬预算/完整发布人审未验收；checkpoint revision 不是 Workbench CAS 写入能力
本次仅增强外置服务证据，沿用原候选组织政策/checkpoint 证据；不把 Mem0/WeKnora 全部上游功能算成 CRM 自研。
提示契约不保证服从；条件提醒仅 email，不能扩大为所有空字段；不等于 checkpoint CAS。

**源码证据**：E28 `lib/agent-engine/agent/org-memory.ts`；E29 `lib/agent-engine/agent/customer-memory.ts`；E30 `lib/ai/integrations/mem0.ts`；E31 `lib/ai/knowledge/busca.ts`；E32 `lib/ai/knowledge/evidence.ts`；E33 `lib/ai/integrations/weknora.ts`；E89 `lib/agent-engine/agent/context-builder.ts`；E90 `lib/agent-engine/agent/inbound-turn.ts`

**CodeWiki 导航**：17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md、15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、1-xiang-mu-zong-lan-ba-crm-dang-zuo-zhi-neng-ti-de-ye-wu-shi-shi-di-zuo.md、11-pi-agent-core-hui-he-bian-pai-ru-zhan-hui-he-shang-xia-wen-gou-jian-yu-gong-ju-ding-yi.md

**独立价值**：增强 AR04 时序/未知信息语义；AG07 仍负责精确服务作用域，不另造上下文候选。

相邻候选：AG06、AG07、AG08、AG09、AG10；合并或替换时避免重复同一故事。

**面试追问**

- 为何前置 checkpoint 要标为旧状态？
- 空字段与信息不存在有什么差别？
- 为何提醒仅 email=null 时加入？

### AR06 · 对客渠道与内部协作的授权拓扑

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：跨境销售在 WhatsApp 对客户沟通、在飞书向同事补充事实，两类消息的身份和效果不同

**决策与取舍**：对客外发与内部事实输入分开建模和授权。跨系统事实进入分析不等于跨系统权限转移；显式授权与持久收发增加步骤，但减少隐式承诺

**实现机制**：WhatsApp 渠道/回复消费边界；Feishu 身份线程映射、验签、加密 inbox/outbox、持久作业和受限续跑

**工程结果**：内部信息可供分析，但不能自动扩大为报价或客户外发批准

**项目级 STAR 示例**

- **对客渠道与内部协作的授权拓扑**：围绕 WhatsApp 对客沟通与飞书内部协作，按消息用途划分身份和副作用边界；飞书接口经成员/线程校验后将加密事实交给持久 Worker 续跑，内部回复不自动授予报价或对客发送权限，使跨系统协作仍受 CRM 授权约束。

**使用边界**：飞书为接口实现，真实企业端到端未验收；普通 Workbench 发送生产者断点仍在，不能写两渠道全闭环或飞书卡片审批

**源码证据**：E14 `lib/channels/index.ts`；E15 `app/api/v1/messages/_handler.ts`；E16 `lib/agent-engine/agent/approved-reply.ts`；E37 `lib/ai/internal-collaboration/feishu-binding.ts`；E38 `lib/ai/internal-collaboration/feishu-webhook.ts`；E39 `lib/ai/internal-collaboration/feishu-mission.ts`；E40 `lib/ai/internal-collaboration/feishu-question.ts`；E41 `lib/ai/internal-collaboration/feishu-question-job.ts`；E42 `lib/ai/internal-collaboration/feishu-inbox-job.ts`；E43 `lib/ai/agents/mission-internal-response.ts`；E27 `lib/ai/agents/tool-effects.ts`

相邻候选：BE04、BE05、IM01、IM02、IM03、IM04；合并或替换时避免重复同一故事。

**面试追问**

- 同事补充事实与经理批准外发有何区别？
- 为什么飞书身份映射不能靠显示名？
- 两个渠道都有 API 为什么还不能称业务闭环？

### BA01 · 请求接入与长任务执行分离

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：AI 分析耗时、可中断，HTTP 请求寿命不能成为任务寿命

**决策与取舍**：API 负责接入契约与持久任务，Worker 负责执行。引入异步状态查询和失败分支，换取任务不依赖单次 HTTP 生命周期；不假装分步写入天然原子

**实现机制**：鉴权与 Zod 校验、组织/模型资格核对、保存 Run、enqueue 后返回 queued、后台读取状态执行

**工程结果**：任务接受与任务完成分离，队列失败有独立状态

**项目级 STAR 示例**

- **请求接入与长任务执行分离**：将 AI 任务的请求接入与执行分离：API 完成鉴权、输入及 CRM 作用域校验后保存 Run 并入队，由 Worker 读取持久状态执行；对保存、入队和运行失败分别记录，让请求返回不被误认为业务任务完成。

**使用边界**：Workbench Run/事件/enqueue 是分步写入及失败标记，不是单一原子事务；分离不是已证明的无限水平扩展或性能指标

**源码证据**：E51 `app/api/v1/ai/workbench/runs/route.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E11 `lib/agent-engine/queue/queue.ts`；E10 `lib/auth/require-role.ts`

相邻候选：FS06、AG02、BE02；合并或替换时避免重复同一故事。

**面试追问**

- 为什么不能在 Route Handler 等完整 Agent 执行？
- Run 已创建但 enqueue 失败时客户端应看到什么？
- 201 queued 与业务结果有什么关系？

### BA02 · 跨 API 与 Worker 的多租户信任边界

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：后台服务角色和跨系统任务不能仅依赖浏览器会话的 RLS

**决策与取舍**：组织身份从可信入口解析，并显式随任务传播和重验。会话与服务后台使用不同信任模型；增加显式 org 传递和资源校验，避免把管理员客户端当授权证据

**实现机制**：有效成员/角色解析、RLS 查询、service-role 组织过滤、job.organization_id 与资源作用域核对

**工程结果**：把数据隔离扩展到异步执行路径，而非只在页面登录时检查

**项目级 STAR 示例**

- **跨 API 与 Worker 的多租户信任边界**：为多租户 CRM 建立贯穿 API 与 Worker 的可信组织作用域：入口从会话和成员关系解析权限，后台任务携带组织标识并在资源查询中复核，结合 RLS 与 service-role 路径的显式过滤，避免异步执行绕过租户边界。

**使用边界**：只证明已检查的调用路径；service_role 绕过 RLS，仍需逐入口审计，不能声称所有 API 零越权或合规认证

**源码证据**：E10 `lib/auth/require-role.ts`；E51 `app/api/v1/ai/workbench/runs/route.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E25 `lib/ai/agents/workbench-collaboration.ts`；E39 `lib/ai/internal-collaboration/feishu-mission.ts`

相邻候选：BE01、BE06、IM01；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 RLS 无法替代 service-role 路径的组织过滤？
- 队列 payload 能自行决定 tenant 吗？
- 成员权限在任务等待期间撤销怎么办？

### BA03 · SQL 队列的并发调度与执行所有权

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：重复事件、多 Worker 和同客户顺序可能互相冲突，旧进程不能继续占有执行权

**决策与取舍**：数据库约束领取；队列结算按领取身份条件更新，Workbench 业务副作用做租约前置复查。队列在本地 DB 内用条件结算明确归属；业务状态更新仍有前置检查路径。需要区分这两种强度，不把 guard 一概说成原子 fencing

**实现机制**：带 contact_id 作业的 lane 去重；SKIP LOCKED 和短 claim 事务；队列完成/失败更新的领取身份条件；Workbench 副作用前租约复查

**工程结果**：区分任务能否被领取与当前 Worker 是否仍有权提交

**项目级 STAR 示例**

- **SQL 队列的并发调度与执行所有权**：在 PostgreSQL 队列中区分调度与执行所有权：对带客户标识的作业按串行通道去重，用 SKIP LOCKED 和短事务锁协调领取并发；队列结算携带 Worker/领取时间条件，Workbench 关键副作用另做租约复查，使不同层的执行权可检查。

**使用边界**：容量限制仅同一 PostgreSQL；普通 Workbench 为 NULL contact lane，按作业分 lane。队列结算的条件更新不能推广为全部 Run 写入的事务内 fence；前置检查与部分业务写入有时间窗口，远端 exactly-once 不保证

**源码证据**：E11 `lib/agent-engine/queue/queue.ts`；E12 `lib/agent-engine/queue/claim.ts`；E13 `lib/ai/agents/workbench-job-lease.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E57 `workers/agent-worker/main.ts`

相邻候选：BE02、BE03、AR02；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 SKIP LOCKED 单独不足以保证同客户串行？
- 全局并发锁为什么只覆盖 claim 而不是模型运行？
- 旧 Worker 与新 Worker 如何区分执行身份？

### BA04 · 按业务语义选择事务、OCC 与版本固定

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：同事务接收、多人编辑和长时间跟进需要不同的一致性承诺

**决策与取舍**：按边界选机制，不承诺跨系统大事务。事务解决局部原子性，OCC 减少交互持锁，版本固定防执行逻辑漂移；每种机制承诺不同且不能互相替代

**实现机制**：飞书事实/作业同事务；商机移动 expected_updated_at OCC；跟进入组固定流程版本并保护人工暂停

**工程结果**：让并发冲突、执行版本和人工干预具有明确规则

**项目级 STAR 示例**

- **按业务语义选择事务、OCC 与版本固定**：按 CRM 场景选择一致性策略：飞书事实与作业同事务落库，商机编辑以版本条件更新暴露并发冲突，长期跟进固定流程版本并用状态守卫保护人工暂停，将原子接收、并发编辑和持续执行分别约束。

**使用边界**：同事务仅限已核实飞书收发记录与 enqueue；Workbench 接入不是单事务；人工暂停守卫不是所有操作的全局强一致

**源码证据**：E39 `lib/ai/internal-collaboration/feishu-mission.ts`；E40 `lib/ai/internal-collaboration/feishu-question.ts`；E02 `app/api/v1/leads/[id]/move/route.ts`；E08 `lib/followup/enroll.ts`；E17 `lib/followup/intervencao.ts`；E18 `lib/followup/turn-bridge.ts`

相邻候选：FS01、FS04、BE07、IM02、IM03；合并或替换时避免重复同一故事。

**面试追问**

- 为什么不用一把全局锁包住所有操作？
- 流程发布后，老 enrollment 应读最新图吗？
- 模型执行中人工暂停，晚到结果怎么处理？

### BA05 · 渠道适配与可观察的失败状态

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：WhatsApp 客户通道与飞书内部接口的身份、验签和交付语义不同

**决策与取舍**：适配传输差异，保留各自鉴权、幂等和失败处理。保持不同渠道契约增加分支，但不以抽象统一之名隐藏真实能力、回执和授权差异

**实现机制**：WhatsApp adapter/capability 与 queued 分支；Feishu 验签、digest 去重、持久 inbox/outbox、异步 Worker、过期/needs_review 与回执

**工程结果**：可以区分未配置、待处理、拒绝、超时及交付不确定，而不是只给通用成功

**项目级 STAR 示例**

- **渠道适配与可观察的失败状态**：对外部系统集成保留分层失败语义：WhatsApp 通过渠道适配区分未就绪与排队，飞书内部接口以验签、事件去重和持久收发队列异步处理；将过期、重试耗尽和交付不确定记录为可复核状态，避免把 API 成功等同于消息送达。

**使用边界**：不是同一套统一 omnichannel 总线；两渠道不同实现，飞书真实企业未验收；重试范围不能超出渠道幂等窗口；普通 Workbench 外发仍未闭合

**源码证据**：E14 `lib/channels/index.ts`；E15 `app/api/v1/messages/_handler.ts`；E38 `lib/ai/internal-collaboration/feishu-webhook.ts`；E39 `lib/ai/internal-collaboration/feishu-mission.ts`；E41 `lib/ai/internal-collaboration/feishu-question-job.ts`；E42 `lib/ai/internal-collaboration/feishu-inbox-job.ts`

相邻候选：BE04、BE05、IM02、IM03、AR06；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 WhatsApp queued 和 Feishu sent 不能直接映射为客户已收到？
- 验签通过与业务授权通过有什么区别？
- 哪些失败该重试，哪些必须 needs_review？

### BE01 · 租户边界与角色校验

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：商家组织共享一套应用时，角色与数据作用域不能由表单控制

**决策与取舍**：可信会话解析组织，权限与数据库政策同源。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：getUser、membership、fn_user_role_in_org、Route Handler guard 与 RLS 协作

**工程结果**：在核实路径上拒绝越权/失效成员访问

**项目级 STAR 示例**

- **租户边界与角色校验**：围绕多商家 CRM 的数据隔离要求，在 API 入口从可信会话解析组织并读取数据库角色，配合 RLS 与资源组织过滤，使客户资料和商机操作不依赖浏览器传入的租户声明。

**使用边界**：service_role 会绕过 RLS，仍须逐路由核对 organization_id；不能声称零漏洞或合规认证

**源码证据**：E10 `lib/auth/require-role.ts`；E02 `app/api/v1/leads/[id]/move/route.ts`；E06 `app/api/v1/contacts/route.ts`

**面试追问**

- 为什么有 RLS 仍要应用层检查？
- service_role 使用路径怎么证明组织隔离？

### BE02 · SQL 持久队列与客户串行通道

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：客户事件可能重复交付，多 Worker 不能并发打乱同一客户执行

**决策与取舍**：数据库内完成去重、抢占与并发限制。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：事件唯一键；仅对带 contact_id 的作业按客户 lane 去重；SKIP LOCKED；短 claim 事务 advisory lock

**工程结果**：形成可恢复的作业状态与同客户并发边界

**项目级 STAR 示例**

- **SQL 持久队列与客户串行通道**：在 PostgreSQL 持久作业队列中使用事件标识去重，对带客户标识的作业按串行通道配合 SKIP LOCKED 抢占，并在短事务内协调领取容量，使任务状态和已声明的并发范围可追踪。

**使用边界**：SQL 为持久队列，Redis 不是队列事实源；NULL contact_id 作业按自身 id 分 lane，普通 Workbench 即属此类；同客户串行不覆盖全部作业，事件去重不等于跨系统 exactly-once

**源码证据**：E11 `lib/agent-engine/queue/queue.ts`；E12 `lib/agent-engine/queue/claim.ts`

**面试追问**

- 为什么同批先按客户去重？
- advisory lock 是锁 claim 还是锁整次模型运行？

### BE03 · Worker 租约与失租前置检查

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：Worker 超时或崩溃后，旧进程可能晚到并继续写状态

**决策与取舍**：把本次 claim 身份带到副作用前检查。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：job id、worker id、原精度取得时间组成领取身份，关键副作用前查询当前租约

**工程结果**：在已检查路径检测到租约失效时停止后续步骤

**项目级 STAR 示例**

- **Worker 租约与失租前置检查**：针对长任务超时和 Worker 重启后的晚到执行，在关键副作用前核对作业、Worker 与领取时间，检测到租约失效时拒绝继续，并保留持久状态用于诊断与恢复。

**使用边界**：Workbench 部分检查和状态更新为分开请求，存在检查后变化窗口；不能承诺所有写入事务内 fencing，也不能撤回已发出的远程请求

**源码证据**：E12 `lib/agent-engine/queue/claim.ts`；E13 `lib/ai/agents/workbench-job-lease.ts`；E22 `lib/ai/agents/workbench-start-job.ts`

相邻候选：AG02；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 Date 丢失微秒会影响 fence？
- 检查租约后到远程调用之间还有什么窗口？

### BE04 · 渠道能力适配与失败分类

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：不同 WhatsApp provider 的支持能力与发送前置条件不同

**决策与取舍**：集中适配 provider，业务层显式处理可用性。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：getAdapter fail-closed；渠道配置、归档、会话工作状态和 queued/fail 分支

**工程结果**：把无法发送和等待发送区分为可观察状态

**项目级 STAR 示例**

- **渠道能力适配与失败分类**：针对 WhatsApp 通道配置和 provider 能力差异，设置渠道适配边界并在发送入口区分归档、未就绪与排队状态，避免以一个通用成功状态掩盖外部消息尚未交付。

**使用边界**：只写核实的 provider 和能力；不能包装为全渠道统一收发或真实客户已送达

**源码证据**：E14 `lib/channels/index.ts`；E15 `app/api/v1/messages/_handler.ts`

**面试追问**

- provider 未知为何不能选默认适配器？
- HTTP 成功、CRM queued、渠道 receipt 各证明什么？

### BE05 · 辅助回复的审批与发送账本

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：销售对外回复需要人工确认，审批后任务可能重试

**决策与取舍**：将草稿确认与独立发送作业连接。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：approved_reply worker 读取版本/状态、执行正式发送消费路径、记录结果

**工程结果**：支持对审批和发送结果分步核对

**项目级 STAR 示例**

- **辅助回复的审批与发送账本**：在辅助 CRM 回复路径中，将待确认草稿与独立发送作业分离，由正式消费者复核状态后执行外部发送并记录结果，保留重试与人工复核的边界。

**使用边界**：辅助回复路径存在，不等于 Workbench 普通文字已生成 send_message 提案；历史受控 receiver 不等于真实 WhatsApp 验收

**源码证据**：E16 `lib/agent-engine/agent/approved-reply.ts`；E11 `lib/agent-engine/queue/queue.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

相邻候选：AG05；合并或替换时避免重复同一故事。

**面试追问**

- 审批的是哪一版正文？
- 重复审批、网络不确定和返回失败分别怎么处理？

### BE06 · 外置开源服务的安装绑定与组织启用契约

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：Mem0、WeKnora、Langfuse 独立部署，外部账号/项目若错绑会混入其他组织资料。

**决策与取舍**：服务端可信安装绑定和组织管理员启用共同授权；产品 API 不接受任意 URL/凭据。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：Zod 只允许 origin、拒绝重复 org/provider 和共享 Langfuse origin/public_key；WeKnora KB 白名单+organization visibility；启用使用 revision OCC，configured 与 connectivity_verified 分开；同源 egress、禁跳转与 timeout。

**工程结果**：无绑定默认关闭，非法可选配置不使 CRM 启动失败；本地 readiness 不伪装为真实连通。

**开源接入**：Mem0、WeKnora、Langfuse

**项目级 STAR 示例**

- **外部服务与组织绑定**：为独立部署的 Mem0、WeKnora 和 Langfuse 建立服务端安装绑定与管理员启用两层契约，限制目标 origin、知识库范围和独立观测项目，启用更新核对版本；界面区分配置就绪与实际连通，避免把租户元数据当作外部访问授权。

**使用边界**：不代表任意第三方已联通；不可把仓库配置例子当现网配置
不是全服务 SSRF/供应商 ACL 认证；共享数据库资源仍会竞争；Mem0 user_id 不是独立 ACL，Langfuse metadata 也不是 ACL。

**源码证据**：E55 `lib/ai/integrations/config.ts`；E30 `lib/ai/integrations/mem0.ts`；E34 `lib/ai/integrations/langfuse.ts`；E79 `lib/ai/integrations/http.ts`；E80 `app/api/v1/ai/integrations/route.ts`

**CodeWiki 导航**：15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md

**独立价值**：增强既有候选的具体接线与边界，不新增同义候选；与相关主候选选其一或以面试层递进。

相邻候选：BA02、AR04、AG10、AG11；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 Langfuse 的 metadata organizationId 不是 ACL？
- Mem0 关闭后 CRM 确认事实是否还能读取？

### BE07 · 人工暂停优先的跟进执行

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：销售人工暂停跟进时，已在运行的 Worker 可能回写旧状态

**决策与取舍**：以持久执行边界和条件写入保护人工操作。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：检查 active/waiting_reply、节点和版本；乐观守卫不覆盖暂停

**工程结果**：晚到结果不能无条件恢复被暂停的执行

**项目级 STAR 示例**

- **人工暂停优先的跟进执行**：围绕销售人工暂停与自动跟进并发的情况，将执行实例、当前节点和服务上下文作为回写前提，以条件更新阻止晚到 Worker 覆盖暂停决定，并显式处理过期节点。

**使用边界**：只证明所列守卫；不把自动跟进等同于已实现全销售生命周期无人值守

**源码证据**：E17 `lib/followup/intervencao.ts`；E18 `lib/followup/turn-bridge.ts`；E08 `lib/followup/enroll.ts`

**面试追问**

- 暂停发生在模型调用中会怎样？
- 旧节点返回结果如何识别？

### AG01 · Pi 执行与模型接入边界

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：CRM 业务逻辑不能与单一模型 SDK 深耦合

**决策与取舍**：业务 turn 负责政策，Pi 负责 Agent loop，Gateway 负责模型与使用记录。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：Pi Agent Core/Pi AI 0.86.1、provider/BYOK 解析、统一 runModelCall 接口

**工程结果**：模型执行与 CRM 业务状态拥有清楚职责

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **Pi 执行与模型接入边界**：将 CRM 业务回合与模型执行解耦，以 Pi Agent Core 承载 Agent loop，由模型接入层处理 provider、租户 BYOK 和用量记录，使客户上下文、工具结果与业务政策不依赖单一模型 SDK。

**使用边界**：不要只因安装 @ai-sdk 包就说主 Agent loop 用 Vercel AI SDK；各 provider 完整兼容矩阵未证明

**源码证据**：E19 `lib/agent-runtime/pi/runtime.ts`；E20 `lib/agent-engine/edge/llm/run-model-call.ts`；E21 `lib/agent-engine/edge/llm/credentials.ts`；E46 `package.json`

**面试追问**

- 谁拥有 tool loop，谁拥有发送政策？
- BYOK 配置存在时能回退到平台 key 吗？

### AG02 · 持久 Run 与受限恢复

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：销售分析任务可能被进程中断，但已读取结果不应只存在内存

**决策与取舍**：Run 状态与 Pi 消息持久化，恢复重新检查上下文。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：持久 messages、版本、scope、lease；重试恢复状态与提案检查

**工程结果**：可以检查已保存阶段并继续符合前置条件的执行

**项目级 STAR 示例**

- **持久 Run 与受限恢复**：针对 CRM 分析任务中断，持久化 Run 状态与 Pi 消息，在恢复时重新解析客户作用域并检查版本和租约，保留已观察材料，同时把不确定写入转交复核。

**使用边界**：恢复不等于所有副作用 exactly-once；普通 Workbench 发送提案生成链仍不完整

**源码证据**：E22 `lib/ai/agents/workbench-start-job.ts`；E23 `lib/ai/agents/run-resumed-workbench-turn.ts`；E13 `lib/ai/agents/workbench-job-lease.ts`

**面试追问**

- checkpoint 保存在哪？
- 恢复遇到可能已完成的写入，为什么不能盲目重发？

### AG03 · 只读 specialists 与冲突汇总

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：商机复盘需要多角度读取，结论可能基于不同记录版本

**决策与取舍**：specialist 受只读权限和父运行协调约束。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：独立子运行、执行身份、取消；汇总字段值 hash 与 evidence revision 冲突

**工程结果**：把分歧显式交回父 Agent 核对

**项目级 STAR 示例**

- **只读 specialists 与冲突汇总**：针对商机复盘的多角度分析，组织只读 specialist 子运行并持久化各自状态，汇总相同 CRM 字段和知识来源的版本分歧，让父 Agent 明确处理冲突和局部失败。

**使用边界**：确有独立子运行，仍不能宣称任意多 Agent 全自治；历史真实模型结果为 needs_review，specialist/resume 总预算非严格硬上限

**源码证据**：E24 `lib/ai/agents/collaboration-runtime.ts`；E25 `lib/ai/agents/workbench-collaboration.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**面试追问**

- 并行工具调用与 specialist Agent loop 有何不同？
- 两段同文档不同 chunk 是否必然冲突？

### AG04 · 跨 Mission 续跑与专家调用的累计预算

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：商机任务等待回复后续跑，按单 Run 计费会漏掉前轮与专家消耗，未知成本不能当免费。

**决策与取舍**：用 Mission 总账核对后续调用，未知成本阻断；Mission 专家串行减少旧余额竞争。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：llm_calls 归集同组织 Mission roots/直属 children 的 input/output tokens、cost、unknown_cost_calls；调用前检查总账，回合后比较累计量与剩余额度；Mission 协作 maxParallel=1，常规评审可并行。

**工程结果**：续跑和直属专家有统一预算口径，成功调用 cost=null 可返回 unknown_cost 阻断原因。

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **跨 Mission 续跑与专家调用的累计预算**：将 Mission 续跑与直属专家调用归入同一用量账本，调用前核对累计 token、费用和未知成本，回合后检查剩余额度；Mission 专家串行以减少共享余额预检窗口，并保留预算不可核对与额度耗尽的独立原因。

**使用边界**：不是每次 provider 请求前的硬成本预留；单次请求、specialist、resume 聚合可能超剩余额度；不写绝不超预算
无请求级原子额度预留，单次生成仍可超余额；并发入口不能保证全局硬预算；不是任意深度子树聚合。

**源码证据**：E20 `lib/agent-engine/edge/llm/run-model-call.ts`；E26 `lib/agent-engine/agent/pi-turn-execution.ts`；E53 `lib/ai/agents/workbench-usage.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`；E86 `lib/ai/agents/mission-budget.ts`；E87 `lib/ai/agents/collaboration.ts`；E22 `lib/ai/agents/workbench-start-job.ts`

**CodeWiki 导航**：12-mo-xing-wang-guan-byok-ping-ju-mo-xing-bang-ding-yu-suan-ding-jie-yong-liang-yu-shen-ji.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、14-duo-zhi-neng-ti-xie-zuo-zhu-guan-bing-xing-diao-du-zhuan-zhi-zhi-xing-zu-yue-yu-ping-ce-zheng-ju.md

**独立价值**：增强 AG04 累计量/跨运行账本，与模型路由 BYOK 不同。

相邻候选：AR02、AR03；合并或替换时避免重复同一故事。

**面试追问**

- unknown cost 为什么不能置零？
- Mission 专家为何串行？
- 严格费用上限还缺哪种原子预留？

### AG05 · 工具效果分类与审批边界

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：CRM 读取、可逆写入和客户外发的风险不同

**决策与取舍**：按照 effect 对工具暴露和执行政策分层。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：read-only、reversible lead update、internal question、customer send 使用不同守卫

**工程结果**：可以独立审查工具的权限和副作用政策

**项目级 STAR 示例**

- **工具效果分类与审批边界**：按 CRM 工具的业务影响区分只读查询、可逆记录更新和外部动作，为各类工具设置不同的执行与审批边界，使销售分析与可能影响客户的操作不会共享同一授权假设。

**使用边界**：当前 start/resume candidates=[]，普通文字不产出可发送提案；不能写全链路审批发送闭环

**源码证据**：E27 `lib/ai/agents/tool-effects.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E56 `lib/agent-engine/edge/crm/mcp-tools.ts`

相邻候选：BE05；合并或替换时避免重复同一故事。

**面试追问**

- 模型能看见 send_message 就等于能直接发送吗？
- 为什么实现消费者仍不证明生产者连上了？

### AG06 · 组织政策的发布版本

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：恢复运行时若继续使用旧政策，记录版本与实际 prompt 会不一致

**决策与取舍**：组织记忆按发布版本加载且恢复重组 system 指令。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：发布内容、provenance、composeSystemPrompt 与恢复时替换初始系统指令

**工程结果**：被记录的组织政策与本次模型输入一致

**项目级 STAR 示例**

- **组织政策的发布版本**：针对恢复执行仍可能沿用旧公司政策的问题，将组织记忆按发布版本加载并记录来源，恢复时以新解析的政策重组系统指令，同时保留历史工具结果与执行上下文。

**使用边界**：组织政策、客户偏好和公司 Wiki 权威不同；发布版本不保证政策内容本身正确

**源码证据**：E28 `lib/agent-engine/agent/org-memory.ts`；E23 `lib/ai/agents/run-resumed-workbench-turn.ts`；E19 `lib/agent-runtime/pi/runtime.ts`

**面试追问**

- 只记录新 policy version 为什么不够？
- 替换 system prompt 后哪些消息仍需保留？

### AG07 · 客户 checkpoint 的服务边界

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：同一客户跨会话或不同服务阶段的历史不能无差别拼接

**决策与取舍**：checkpoint 绑定精确服务上下文。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：organization/contact/conversation/service revision/demand revision；读后重验匿名化和合并

**工程结果**：不回退读取另一服务上下文的残余记忆

**项目级 STAR 示例**

- **客户 checkpoint 的服务边界**：针对同一客户跨会话和服务阶段的历史混用风险，将 checkpoint 绑定组织、客户、会话及服务版本，读取后再次验证上下文与匿名化状态，避免把残余历史重新暴露给当前任务。

**使用边界**：checkpoint revision 是来源，不意味着 Workbench 已能 CAS 写 checkpoint；不等于自动长期语义记忆

**源码证据**：E29 `lib/agent-engine/agent/customer-memory.ts`

**面试追问**

- 为何只按 contactId 查询不够？
- 读取后再次检查匿名化解决什么并发窗口？

### IM01 · 飞书身份与 CRM 成员显式绑定

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：内部同事的聊天身份不能仅凭显示名获得商机数据访问

**决策与取舍**：组织与成员通过一次性绑定建立身份映射。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：绑定请求、成员资格检查、provider tenant/openId 关联

**工程结果**：内部协作输入具有可检查的身份来源

**项目级 STAR 示例**

- **飞书身份与 CRM 成员显式绑定**：面向商家内部飞书协作，预留显式身份绑定接口，将外部成员映射到 CRM 组织及有效成员，避免根据显示名或聊天文本推断访问权限。

**使用边界**：接口代码已存在，但真实企业安装/绑定未验收；不称已经接入客户企业

**源码证据**：E37 `lib/ai/internal-collaboration/feishu-binding.ts`；E38 `lib/ai/internal-collaboration/feishu-webhook.ts`

**面试追问**

- 一次性绑定为何不能由任意 chat text 触发？
- 成员撤销后旧映射会怎样？

### IM02 · 飞书验签与加密持久 inbox

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：内部补充事实回调需快速应答且不可让模型阻塞 webhook

**决策与取舍**：验签后先持久化事实与作业，再异步处理。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：原始 body 签名/时间窗、tenant/thread/member 映射、加密 inbox、同事务 enqueue、digest 去重

**工程结果**：提供可重放诊断与受限保留的回调处理接口

**项目级 STAR 示例**

- **飞书验签与加密持久 inbox**：为飞书内部事实回传接口设计验签与持久接收链路：先核对租户、线程及成员映射，将加密内容与异步作业同事务提交，再由 Worker 处理，避免 webhook 等待模型执行。

**使用边界**：Feishu 使用 timestamp+nonce+encryptKey+rawBody 的 SHA-256 签名，不要写成 HMAC；尚无真实飞书端到端验收

**源码证据**：E38 `lib/ai/internal-collaboration/feishu-webhook.ts`；E39 `lib/ai/internal-collaboration/feishu-mission.ts`；E42 `lib/ai/internal-collaboration/feishu-inbox-job.ts`

**面试追问**

- 为什么重复 eventId 还要比较 digest？
- 为什么完成后清正文仍保留事件标识？

### IM03 · 飞书提问 outbox 与审批

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：向内部同事发出问题也是外部系统副作用，模型不能越过审批

**决策与取舍**：经理确认后创建持久 outbox。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：Mission→Run→Proposal 锁顺序、有效成员、问题 hash、requestKey、发送回执

**工程结果**：把内部提问的授权与投递状态分离

**项目级 STAR 示例**

- **飞书提问 outbox 与审批**：在飞书内部提问接口中，将经理确认、问题内容和目标成员绑定后写入持久 outbox，由 Worker 执行投递并记录回执，保留幂等冲突与待复核状态。

**使用边界**：代码级接口；未验证真实企业投递；不能写成飞书卡片审批或通用 OA 审批引擎

**源码证据**：E40 `lib/ai/internal-collaboration/feishu-question.ts`；E41 `lib/ai/internal-collaboration/feishu-question-job.ts`

**面试追问**

- 为什么补充事实与批准发送要走不同入口？
- 同 requestKey 换问题内容为何要拒绝？

### IM04 · 内部事实续跑不等于批准外发

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：同事补充供货信息后可以继续分析，但不能自动批准给客户报价

**决策与取舍**：Mission waiting_internal 与客户外发权限分离。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：验证回复来源、Mission 锁、续跑输入账本、租约/过期检查

**工程结果**：内部事实与对客承诺保持独立授权边界

**项目级 STAR 示例**

- **内部事实续跑不等于批准外发**：在持续商机任务的内部协作接口中，将飞书回复作为带来源的事实输入触发受限续跑，重新检查任务、身份和期限；内部补充不自动转化为报价或 WhatsApp 外发批准。

**使用边界**：Feishu 接口未真机验收；普通 Workbench 外发生产者缺口仍在；不把整条链写成已落地闭环

**源码证据**：E43 `lib/ai/agents/mission-internal-response.ts`；E42 `lib/ai/internal-collaboration/feishu-inbox-job.ts`；E40 `lib/ai/internal-collaboration/feishu-question.ts`

**面试追问**

- 收到“可以”为什么不能批准报价？
- mission 取消后晚到的飞书回复如何处理？

### GW01 · Model Gateway 与组织 BYOK 路由一致性

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：客户调查与辅助任务采用不同模型，组织在面板切换 provider、用途绑定或凭据后，决策可能与实际装配的密钥不一致

**决策与取舍**：将组织配置、Agent 覆盖和用途绑定统一到网关决策，再按决策装配实际 provider 与凭据。将组织配置、Agent 覆盖和用途绑定统一到网关决策，再按决策装配实际 provider 与凭据

**实现机制**：调用入口解析可信组织配置与用途绑定，provider 或 credential 发生变化时重解析；凭据校验组织、激活与验证状态并即时解密；模型与参数白名单检查后进入 Pi Runtime，保留用量和调用记录

**工程结果**：模型选择和实际凭据装配有一致的决策来源，错误配置有明确拒绝路径，多模型用量可归到业务运行

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **Model Gateway 与组织 BYOK**：为客户调查和辅助任务的多模型选择建立统一网关，将组织配置、Agent 覆盖与用途绑定汇入同一决策；provider 或凭据变化时重新解析，校验组织归属及有效状态后即时解密，并在进入 Pi Runtime 前检查模型与参数，使面板选择、实际调用和用量记录有可追查的一致依据。

**使用边界**：本轮静态核查，未重新验证全部 provider；配置与支持名单不证明每个模型真实兼容；月度预检和 after-turn 预算不等于并发调用无超支或 provider 硬上限；不得将安全设计升级为绝无密钥泄漏

**源码证据**：E20 `lib/agent-engine/edge/llm/run-model-call.ts`；E21 `lib/agent-engine/edge/llm/credentials.ts`；E75 `lib/ai/credentials.ts`

**CodeWiki 导航**：12-mo-xing-wang-guan-byok-ping-ju-mo-xing-bang-ding-yu-suan-ding-jie-yong-liang-yu-shen-ji.md

**独立价值**：AG01 证明 Pi 执行内核边界，AG04 证明累计预算；本项单独证明面板模型决策到实际凭据装配的一致性。

相邻候选：AG01、AG04、FS05；合并或替换时避免重复同一故事。

**面试追问**

- 为什么不能只比较路由来源标签，而必须比较实际 provider 与 credential？
- 用途绑定和 Agent 覆盖的优先级怎样影响凭据装配？
- 支持某 provider 和真实兼容验收有什么区别？

### BE09 · 外部记忆未知写入与隐私清理对账

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：人工确认客户偏好同步到 Mem0 时，超时 ADD 可能稍后提交；撤销本地事实不能仅凭一次空 GET 宣称外部已删。

**决策与取舍**：不把所有故障简单重试；区分未启动、在途、确认、未知写入，未知结果只允许对账。。不把所有故障简单重试；区分未启动、在途、确认、未知写入，未知结果只允许对账。

**实现机制**：事实与同步事件同事务，request_key/content hash 去重；每条事实 opaque receipt/user scope；in_flight/unknown 时查同一 receipt 而不重发 ADD；人工确认请求已结束后 reconcile；删除立即清空本地正文并保留无正文墓碑，远端删除后复读，未验证清理阻止组织删除。

**工程结果**：本地不可见和远端清理分开表示；未知请求不盲重放，清理回执不会在组织删除时先丢失。

**开源接入**：Mem0

**项目级 STAR 示例**

- **外部记忆同步与未知效果对账**：针对客户偏好同步超时仍可能迟到写入的问题，将 SQL 事实和同步事件同事务保存，并以单条回执和写入状态识别外部效果；未知 ADD 仅对账、经人工确认再结算。客户撤销立即清空本地正文，远端清理复读后才确认完成，未核实回执阻止组织删除。

**使用边界**：本地安全等待窗口不是远端完结证明，依赖人工确认；不保证 exactly-once 或自动补偿；当前检索删除不等于向量历史、导出和备份擦除；历史真实联调覆盖正常删除，未知/迟到窗口只有代码及契约测试存在，本次未重跑。

**源码证据**：E30 `lib/ai/integrations/mem0.ts`；E81 `app/api/v1/ai/customer-memory/route.ts`；E82 `supabase/migrations/20261002031000_0406_ai_customer_memories.sql`

**CodeWiki 导航**：15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md

**独立价值**：AG08 讲读取事实权威和排序；本点讲远端副作用的未知状态与删除证明，生命周期问题独立。短简历不要和 AG08 同时重复讲 hash/投影，应按个人贡献选一或合并。

相邻候选：AG08、BA05、BE06；合并或替换时避免重复同一故事。

**面试追问**

- 为什么远端空列表不能证明未知写入不会迟到？
- 本地状态和外部效果各由什么证据证明？

### BE10 · 外置服务投递的独立消费通道与有界降级

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：Mem0 同步或 Langfuse 导出变慢时，客户消息和跟进事件仍需要继续处理，遥测重试不能重复业务或模型调用。

**决策与取舍**：将外部网络投递放到独立 integration lane，CRM 主路径只产生受限投影，隔离投递失败与业务执行。。将外部网络投递放到独立 integration lane，CRM 主路径只产生受限投影，隔离投递失败与业务执行。

**实现机制**：event_log 按 handler lane 过滤 pending/processing 类型；独立 cron 每轮取一条外部作业并补齐有限 lifecycle 投影；停用返回延后 retry，不消耗错误尝试；真实失败有限退避/死信告警；外部 HTTP 禁重定向且有期限，投影 DB/observer 有界等待；导出稳定 IDs、原时间及 canonical scores。

**工程结果**：外部作业不占 business drain batch；停用保留待投递记录，重试仅重放投影，无额外 Agent/Judge。

**开源接入**：Mem0、Langfuse

**项目级 STAR 示例**

- **外部服务投递与业务事件隔离**：将 Mem0 同步和 Langfuse 观测投递划入独立消费通道，业务 drain 按事件类型排除外部批次；专用入口限制远端作业，停用保留待投递状态，失败进入有限退避与死信告警。投影重试复用观测 ID 和既有 Eval，使外部故障不直接占用客户业务消费批次。

**使用边界**：消费批次隔离不是资源完全隔离，仍共用数据库、进程和基础设施；无吞吐/SLA/长期故障注入验收；本地 enqueue 仍可能失败丢观测，不能承诺遥测永不丢失；HTTP ack 不等于目标落库。

**源码证据**：E83 `lib/event-log/drain.ts`；E84 `app/api/v1/cron/ai-integration-drain/route.ts`；E30 `lib/ai/integrations/mem0.ts`；E34 `lib/ai/integrations/langfuse.ts`；E85 `lib/ai/integrations/db.ts`；E19 `lib/agent-runtime/pi/runtime.ts`；E79 `lib/ai/integrations/http.ts`

**CodeWiki 导航**：15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md

**独立价值**：AG11 讲 Trace 是真实观察以及投影隐私；本点讲异步消费通道、暂停/失败语义和可用性取舍。与 generic queue BA03 不同，不能借用 job_queue 的租约保证来描述 event_log。

相邻候选：AG11、BE09、BA05；合并或替换时避免重复同一故事。

**面试追问**

- integration lane 具体隔离了什么，哪些资源仍共享？
- 为什么重新导出不能重新运行 Agent 或 Judge？

### AG13 · 客户入站驱动 Mission 接续与歧义复核

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：客户回复可能关联多个等待商机，也可能同时触发普通渠道 Agent，造成错误归属或重复回合。

**决策与取舍**：先确定唯一等待 Mission 的接续资格，歧义/超时交人工复核。。先确定唯一等待 Mission 的接续资格，歧义/超时交人工复核。

**实现机制**：CRM drain 先于普通渠道分流调用 wakeMissionsFromInbound；复用接管/静默/allowlist gate，限定同组织/联系人/会话 text inbound；多候选标 ambiguous_customer_reply；唯一任务锁行、wake去重、核 maxRuns/预算/发布版本，事务内创建 Run/wake/初始事件/队列；期限 loop 过期等待转 needs_review。

**工程结果**：已领取入站在该消费者不再起普通回合，歧义/超时有复核原因，入站与接续 Run 可追溯。

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **客户入站驱动 Mission 接续与歧义复核**：将客户回复接入 Mission 接续：先核会话资格与唯一等待任务，事务内落新 Run、唤醒账本及队列，已领取事件不再触发该路径的普通回合；多商机歧义和等待超时转 needs_review，避免任意归属回复或把等待结束判为成功。

**使用边界**：只支持文本唤醒；歧义返回 false，普通渠道后续仍可能执行，不能说全局禁止回复；客户回复不是授权或成功；并发/真实渠道验收未执行。

**源码证据**：E97 `lib/agent-engine/edge/crm/drain.ts`；E98 `lib/ai/agents/mission-wake.ts`；E99 `lib/ai/agents/mission-deadlines.ts`；E57 `workers/agent-worker/main.ts`；E100 `lib/ai/agents/mission-wake.test.ts`

**CodeWiki 导航**：13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md

**独立价值**：AR02 是故障恢复，此项是业务事件归属、等待唤醒和新 Run 接续。

相邻候选：AR02、AG02、AG04、AR05；合并或替换时避免重复同一故事。

**面试追问**

- 两个商机等待回复为何不全唤醒？
- 已领取事件怎样避免普通回合？
- 为什么超时和回复不是授权或成功？

### AG14 · 负责人改方向与进入模型上下文的持久确认

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：负责人要求改谈条件，旧 Run/专家/草稿仍可能按旧目标执行；保存方向不代表模型接收。

**决策与取舍**：以 revision 替换旧运行，用模型上下文探针建立可审查接收确认。。以 revision 替换旧运行，用模型上下文探针建立可审查接收确认。

**实现机制**：manager follow-up API 核角色/组织/幂等 key；方向命令与指定自动写路径共享 advisory lock；旧 root/children/proposals/drafts 取消或过期，暂停旧发送，新 revision 创建 Run/input账本/队列。Pi convertToLlm 核方向仍在最终消息，成功回合发 model_context_consumed；当前 revision、方向消息、同 probeId 同时匹配，保存消息和 consumed_revision/consumed_at/脱敏事件同事务。

**工程结果**：可追踪新方向承接 Run、旧草稿失效原因及方向进入成功模型回合的确认；旧 revision 不继承新确认。

**开源接入**：Pi Agent Core

**项目级 STAR 示例**

- **负责人改方向与进入模型上下文的持久确认**：为负责人补充方向建立 revision 续跑链：幂等接收，取消旧运行/待执行动作、失效草稿并暂停旧发送；以最终上下文探针和保存消息共同确认方向进入成功回合，将确认与运行状态同事务落库，避免把已保存文本误当模型已接收。

**使用边界**：只证明进入模型上下文，不证明理解/服从/业务达成；不是原 Pi turn 即时 steering，也不等于发送审批。Fence 仅参与锁协议的路径，自动 CRM action 不在同 SQL 业务写事务，不是全局隔离。

**源码证据**：E101 `app/api/v1/ai/missions/[id]/follow-up/route.ts`；E43 `lib/ai/agents/mission-internal-response.ts`；E102 `lib/ai/agents/mission-direction-fence.ts`；E103 `lib/ai/agents/mission-direction-consumption.ts`；E19 `lib/agent-runtime/pi/runtime.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E104 `lib/ai/agents/mission-direction-consumption.test.ts`

**CodeWiki 导航**：11-pi-agent-core-hui-he-bian-pai-ru-zhan-hui-he-shang-xia-wen-gou-jian-yu-gong-ju-ding-yi.md、13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md

**独立价值**：不同于旧 Run 恢复或长期记忆；此项处理负责人方向版本、替换旧动作和接收证据。

相邻候选：AR02、AG02、AR04、AG05、AG13；合并或替换时避免重复同一故事。

**面试追问**

- 为何保存文本不能标 consumed？
- 消息与确认为何同事务？
- 方向与发送审批是什么关系？
- advisory lock 仅参与方有什么保证？

## Evo 层：6 个候选

### AR05 · 分层 Eval、外置观测与业务验收

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：模型结束、语义评分、发送账本和销售目标完成具有不同证据，不能互相代替

**决策与取舍**：让 CRM 保留运行事实、独立确定性检查和显式 Judge，Langfuse 只镜像脱敏观测与既有评分，业务验收另行核对。先确定性约束可核验事实，再用语义评价处理语言质量；提高审查成本但不让 Judge 覆盖权限或证据失败

**实现机制**：实际 Pi model/tool observations 经白名单进入 SQL outbox；独立事实覆盖与证据核验先行；既有 Judge 按版本/指纹回放；Langfuse 记录父子执行/attempt 和 canonical scores。；evaluateMission 检查 root/child 失败和审批时序；verifyCustomerDelivery 关联 draft/sendJob/ledger/message、联系人、正文、幂等身份和时间；有限 contract 检验 lead_status/verified send 后入站；人工完成标 human_attested，businessOutcomeVerified 固定 false。

**工程结果**：运行终态、needs_review、遥测投递与业务目标验证分别可查，单个模型分数不覆盖更严格证据缺口

**开源接入**：Langfuse

**项目级 STAR 示例**

- **分层 Eval 与业务结果核验**：对客户任务分别保存运行观察、独立事实覆盖和显式语义 Judge，以 Langfuse 镜像脱敏调用路径及既有分数；Mission 核对审批、发送账本与 CRM 消息的身份和时点，并保留目标尚未独立验证的状态，使模型完成、发送记录和业务验收各有证据边界。

**使用边界**：Judge 分数不是准确率或商业提升；业务验收是具体契约而非通用智能判断；历史总体结果仍 needs_review，当前没有重跑
运行样本为本机合成历史；不是 Langfuse 自动优化、自训练或外部评测平台自动发起的闭环。
发送核验只证明本地账本/CRM 一致，不证明客户阅读；有限契约不涵盖自由文本验收；人工认可不是独立事实。真实渠道未验收，普通 Workbench 外发仍缺接线。

**源码证据**：E34 `lib/ai/integrations/langfuse.ts`；E35 `lib/ai/evals/evaluate-run.ts`；E36 `lib/ai/evals/semantic-judge.ts`；E52 `lib/ai/evals/memory-coverage.test.ts`；E44 `lib/ai/evals/mission-explicit-offer-service.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`；E77 `app/api/v1/ai/workbench/runs/[id]/evaluation/route.ts`；E91 `lib/ai/evals/evaluate-mission.ts`；E92 `lib/ai/evals/mission-acceptance-contract.ts`

**CodeWiki 导航**：13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md、14-duo-zhi-neng-ti-xie-zuo-zhu-guan-bing-xing-diao-du-zhuan-zhi-zhi-xing-zu-yue-yu-ping-ce-zheng-ju.md

**独立价值**：增强 AR05 业务层验收；QA02 的报价原件/收据仍是较窄场景。

相邻候选：AG11、AG12、QA02、EV01；合并或替换时避免重复同一故事。

**面试追问**

- completed 与 human_attested 分别证明什么？
- 为何还需正文和联系人匹配？
- 可观察条件满足与业务未独立验证能否共存？

### AG11 · 真实 Pi 边界观测与外置 Langfuse 脱敏投影

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：销售分析的模型、工具耗时和用量需可追查，但遥测不能把客户正文和隐藏推理导出。

**决策与取舍**：在实际模型流及执行工具边界采样，CRM SQL/outbox 保留规范事实，Langfuse 是可选可视化投影。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：streamFn 和 tool.execute 产生观测；attempt 创建新 span，投递重试保持原 ID/时间；属性白名单与组织/run 哈希；OTLP spans 和 score-only ingestion 分路，评分携 fingerprint/profile/rubric revision。

**工程结果**：可回读父子调用与计量，导出复用既有 Eval，无额外 Judge 调用。

**开源接入**：Langfuse

**项目级 STAR 示例**

- **Trace 与安全观测投影**：为客户分析记录实际 Pi 模型流和工具执行边界，保留耗时、状态与用量，以 SQL outbox 向外置 Langfuse 投递白名单遥测；新执行创建 attempt，投递重试复用 ID 和时间，既有评测按指纹镜像为分数，使调用路径可检查且不额外触发 Judge。

**使用边界**：drain 完成不等于 Langfuse 落库成功；历史回读是本机合成场景，不证明当前连通或生产运行
不是使用 Langfuse 的自动评测/训练系统；HTTP delivered 不证明最终 ClickHouse 落库；不导出 prompt/outputs/args/results/exception/PII；未实现 Langfuse 全量删除协调与备份擦除。

**源码证据**：E34 `lib/ai/integrations/langfuse.ts`；E35 `lib/ai/evals/evaluate-run.ts`；E55 `lib/ai/integrations/config.ts`；E19 `lib/agent-runtime/pi/runtime.ts`；E20 `lib/agent-engine/edge/llm/run-model-call.ts`

**CodeWiki 导航**：13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、15-shi-jian-ri-zhi-qu-dong-de-gong-zuo-jin-cheng-sheng-ming-qu-zhong-tui-bi-yu-si-xin.md

**独立价值**：增强既有候选的具体接线与边界，不新增同义候选；与相关主候选选其一或以面试层递进。

相邻候选：AR05、AG12；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 exporter 不再调用一次 Judge？
- 怎样证明导出后的 trace 真在目标服务？

### AG12 · 来源断言核验与按版本复用的语义 Judge

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：报告引用真实商机却把 open 声称为 won，旧版 Judge 高分不能附着于新材料。

**决策与取舍**：确定性来源/字段核验先行，Judge 独立补充，复用需匹配输入和评测版本。。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：成功工具观察匹配 typed source/允许字段 scalar assertions；输入指纹含 root/children/events/proposals/messages/独立记忆期望/profile；matchingSavedSemanticReview 匹配 completed Judge、rubric、模型身份；合并取更严格 verdict/更低 score。GET 只读复用，POST 显式评测；Judge 失败将原 pass 转 needs_review。

**工程结果**：来源未观察、字段矛盾和语义复核可定位，旧报告受版本条件约束，语义高分不覆盖确定性 fail。

**开源接入**：Langfuse

**项目级 STAR 示例**

- **来源断言核验与按版本复用的语义 Judge**：先核对成功工具观察支持的来源与字段断言，再独立进行语义 Judge；以材料、profile/rubric 和模型身份限制报告复用，变化后拒绝旧评价，以更严格 verdict 合并结果，使语义高分无法覆盖来源或审批失败。

**使用边界**：Judge 分数不是客户效果、真理或生产门禁替代；历史总评仍 needs_review
并非对全数据库自动判真；仅已观察联系人且受读取上限；ID 覆盖不证明语义或业务完成；Langfuse 分数是 CRM Eval 镜像。
只核允许字段当次观察，不证明任意自由文本或当前 CRM 行未变化；Judge 不是业务真理或生产门禁，缓存不是自动优化。

**源码证据**：E35 `lib/ai/evals/evaluate-run.ts`；E36 `lib/ai/evals/semantic-judge.ts`；E52 `lib/ai/evals/memory-coverage.test.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`；E77 `app/api/v1/ai/workbench/runs/[id]/evaluation/route.ts`；E78 `lib/ai/evals/saved-semantic-review.ts`；E34 `lib/ai/integrations/langfuse.ts`；E93 `lib/ai/evals/evidence-provenance.ts`；E94 `lib/ai/evals/run-evaluation.ts`

**CodeWiki 导航**：13-zhi-neng-ti-gong-zuo-tai-chi-jiu-hua-shi-jian-liu-qu-xiao-yu-suan-yu-ren-gong-que-ren-hui-fu.md、17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md、14-duo-zhi-neng-ti-xie-zuo-zhu-guan-bing-xing-diao-du-zhuan-zhi-zhi-xing-zu-yue-yu-ping-ce-zheng-ju.md

**独立价值**：增强单次评测溯源/版本契约；EV01 固定失败材料供回归，不另建同义 Judge。

相邻候选：AR05、AG08、EV01、AG09；合并或替换时避免重复同一故事。

**面试追问**

- 来源被观察与 claim 被证明有什么区别？
- fingerprint 为何不只含 finalText？
- 确定性 fail 与 Judge pass 如何合并？

### QA01 · 分层验证与失败样本保留

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：AI 答案、数据库权限和浏览器流程需要不同验证证据

**决策与取舍**：按测试层次保留结果与环境，不混合计算成功率。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：Vitest/Testing Library、DB 不变量、Playwright、typecheck/lint；历史失败与复验对照

**工程结果**：可区分代码正确性、集成联调与业务复核

**项目级 STAR 示例**

- **分层验证与失败样本保留**：为 CRM 建立单元、数据库不变量和关键浏览器流程的分层验证，保留真实模型失败与修复复验记录，将构建通过、运行完成和业务仍待复核分别记录。

**使用边界**：继承测试资产不能归为本人；历史全量日志不代表当前 commit 全套重跑；测试数不能当业务提升

**源码证据**：E46 `package.json`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**面试追问**

- 为什么单测全绿仍不能证明真实 WhatsApp 发出？
- 如何固定代码树，避免运行中修改使结果失真？

### QA02 · 结构化条款的来源与回执核验

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：客户确认条款必须对应同版原文、同会话及已认证入站来源

**决策与取舍**：对明确条款做可检查验收，不依赖自由文本一句同意。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：条款版本、发送回执、确认码、签名 webhook 与 CRM message 逐条绑定

**工程结果**：提供受限的结构化接受判定组件

**项目级 STAR 示例**

- **结构化条款的来源与回执核验**：针对报价与交期确认，设计结构化条款验收组件，将批准原文、发送回执、同渠道确认信息与已验签入站记录对应，拒绝只凭外部消息 ID 推断客户已接受条款。

**使用边界**：组件与定向证据，不证明普通 Workbench 发送链闭合、客户真实联调、法律身份或所有自由文本条件已确认

**源码证据**：E44 `lib/ai/evals/mission-explicit-offer-service.ts`；E45 `lib/channels/signed-receipt.ts`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**面试追问**

- external_id 为什么不足以证明入站可信？
- structuredTermsAccepted 与任务完成、法律认可有什么区别？

### EV01 · 脱敏失败样本、独立期望事实与版本化回归

适合方向：纯 Agent / AI 全栈；个人归因：待确认。

**场景与问题**：已存 provider 失败有截断/内部草稿泄漏，多专家也会完成但缺知识或确认记忆。

**决策与取舍**：将失败固化为预期结论，用独立事实期望检验观察，为人工迭代提供回归依据。。让独立期望事实和确定性轨迹检查约束任务结论，再将语义复核保留为独立判断，以增加显式契约与检查换取可审查性

**实现机制**：golden corpus 区分 real_run/synthetic_regression，测试固定 profile revision8、verdict/finding code；覆盖未观察来源、字段矛盾、知识空证据、专家 partial/claims缺失、截断、泄漏、无审批动作、取消/冲突；memory coverage 用 independent expected memory IDs 校验完整/partial 读取。

**工程结果**：已有最小失败输入与预期结论可审查，供调整上下文、工具或 rubric 后回归；本次仅核测试源码，未执行。

**项目级 STAR 示例**

- **脱敏失败样本、独立期望事实与版本化回归**：将假引用、字段矛盾、知识缺证、专家 partial、截断及内部草稿泄漏整理为版本化样本，区分脱敏历史运行与合成边界，并用独立确认记忆 ID 校验读取覆盖；固定 verdict 与 finding codes，为人工迭代后的失败回归提供依据。

**使用边界**：测试源码已存在，本次未运行 CRM 单测；未证明自动优化或评测数据已全量接入 CI
real_run 指已存脱敏 fixture provenance，不是本次模型运行；无自动训练、改 prompt 或上线证据，不能写提升率/生产准确率。

**源码证据**：E35 `lib/ai/evals/evaluate-run.ts`；E36 `lib/ai/evals/semantic-judge.ts`；E52 `lib/ai/evals/memory-coverage.test.ts`；E95 `tests/agent-runtime/fixtures/workbench-eval-golden.ts`；E96 `lib/ai/evals/golden-corpus.test.ts`

**CodeWiki 导航**：14-duo-zhi-neng-ti-xie-zuo-zhu-guan-bing-xing-diao-du-zhuan-zhi-zhi-xing-zu-yue-yu-ping-ce-zheng-ju.md、17-zhi-shi-jian-suo-yu-an-zu-hu-ge-chi-de-rag-yin-yong-su-yuan-yu-zheng-ju-que-shi-bao-gao.md

**独立价值**：增强 EV01 样本来源与版本，不新增 Trace/Eval 自动进化。

相邻候选：AR05、AG12、AG11；合并或替换时避免重复同一故事。

**面试追问**

- 真实失败和合成案例为何分开？
- 为何固定 finding code？
- 回归通过能否证明业务目标？

## 产品交互：10 个候选

### FS01 · 商机看板的并发编辑与界面回滚

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：销售协同修改同一商机时，拖拽反馈与服务器真实阶段可能冲突

**决策与取舍**：以服务端版本为准，让乐观 UI 与 OCC 配合。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：TanStack Query snapshot/rollback；expected_updated_at 条件更新；409 触发重读

**工程结果**：冲突显式可见，成功后缓存接收新的服务端版本

**项目级 STAR 示例**

- **商机看板的并发编辑与界面回滚**：围绕多人协同推进商机的场景，将 Kanban 拖拽的乐观更新与服务端乐观并发控制串联：请求携带记录版本，冲突后回滚并重读，成功后回填服务端状态，避免界面继续使用过期版本。

**使用边界**：证明此移动路径，不证明所有写入口均具备 OCC；未测吞吐或冲突率

**源码证据**：E01 `hooks/kanban/useMoveCard.ts`；E02 `app/api/v1/leads/[id]/move/route.ts`

相邻候选：BE01；合并或替换时避免重复同一故事。

**面试追问**

- 为什么只有前端乐观更新不够？
- 连续两次拖拽之间为什么必须回填 updated_at？

### FS02 · 客户 Inbox 的实时与断线补偿

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：客户回复在页面失焦、实时订阅掉线时仍可能继续到达

**决策与取舍**：Realtime 通知和权威重读分工。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：分页查询、消息订阅失效缓存、窗口聚焦重读、保底重同步

**工程结果**：降低界面永久停留旧消息状态的风险

**项目级 STAR 示例**

- **客户 Inbox 的实时与断线补偿**：针对 WhatsApp 客户消息持续到达而销售会切换页面的场景，为 Inbox 组合 Supabase Realtime、分页缓存失效和失焦返回重读，并保留订阅异常时的重同步路径，让消息界面能够重新收敛到服务端记录。

**使用边界**：消息落库/queued 不等于客户已收到；不宣称零丢失、毫秒延迟或全渠道一致性

**源码证据**：E03 `hooks/inbox/useMessagesRealtime.ts`；E04 `hooks/inbox/useSendMessage.ts`

**面试追问**

- Realtime 和 Query cache 谁是真实状态？
- 哪些事件触发重读？queued 与 delivered 怎么区分？

### FS03 · 联系人表单到租户 API

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：联系人资料录入既要及时反馈，也不能信任浏览器提交的租户信息

**决策与取舍**：界面校验与服务端权限/输入验证分层。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：React Hook Form/Zod 表单与 Next.js Route Handler，组织作用域内创建联系人

**工程结果**：形成可追踪的录入和校验路径

**项目级 STAR 示例**

- **联系人表单到租户 API**：围绕销售录入客户资料的工作流，组织 React 表单、字段校验与 Next.js API 的创建链路，在服务端重新检查输入和组织权限，将可编辑的表单状态与可信的 CRM 记录分开。

**使用边界**：不概括为全部联系人字段/标签操作无缺陷；字段清空和部分编辑交互仍需专项验收

**源码证据**：E05 `components/contacts/NewContactDialog.tsx`；E06 `app/api/v1/contacts/route.ts`；E10 `lib/auth/require-role.ts`

**面试追问**

- 前端校验能替代服务端校验吗？
- 创建联系人如何拿到可信的组织范围？

### FS04 · 可视化跟进图与版本固定

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：销售修改跟进流程时，已入组客户不能无意切换到另一套逻辑

**决策与取舍**：区分编辑草稿、已发布版本与客户执行实例。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：React Flow 编辑；发布版本；enrollment 固定 version_id 和 service boundary

**工程结果**：已入组执行有明确的流程版本依据

**项目级 STAR 示例**

- **可视化跟进图与版本固定**：将可视化跟进编排与版本化发布结合：界面维护流程图，发布后客户入组固定流程版本和服务上下文，使后续编辑与既有客户的执行实例保持明确边界。

**使用边界**：有实现不等于每个节点、导航或实际发送均验收；流程发布与 Agent 发布是不同版本机制

**源码证据**：E07 `app/app/ai/followups/[id]/_components/FlowBuilder.tsx`；E08 `lib/followup/enroll.ts`；E54 `lib/followup/publish.ts`

相邻候选：BE07；合并或替换时避免重复同一故事。

**面试追问**

- 为什么 enrollment 不能每次读取最新图？
- 图编辑、发布、入组各存什么？

### FS05 · 凭据管理页的确认后缓存更新

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：新增凭据成功后，慢速二次读取可能让用户误以为保存失败

**决策与取舍**：只把服务器已确认且脱敏的结果写入缓存。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：取消旧请求、成功响应更新列表、后续重读，拒绝时保留原状态

**工程结果**：反馈由已确认服务器结果驱动

**项目级 STAR 示例**

- **凭据管理页的确认后缓存更新**：针对配置保存成功但列表重读延迟的交互问题，使用服务器返回的脱敏记录更新 TanStack Query 缓存并取消旧读取，随后继续校验服务端状态，避免把请求仍在等待或失败伪装成保存成功。

**使用边界**：仅此类已核实 mutation；不读取或展示真实密钥；性能改善无量化

**源码证据**：E09 `app/app/ai/credentials/_components/AddCredentialDialog.tsx`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**面试追问**

- 为什么不是无条件 optimistic success？
- 旧的 GET 返回时怎样避免覆盖新列表？

### FS06 · 工作台界面与运行事实分离

适合方向：AI 全栈 / 纯 Agent；个人归因：待确认。

**场景与问题**：聊天式界面容易让用户把屏幕上的对话误认成共享模型上下文

**决策与取舍**：显示层交互与后端 Run 显式对应。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：创建独立 Run，读取事件、提案、结果、评估；保留各 run 标识

**工程结果**：界面不会成为运行完成/连续记忆的唯一证据

**项目级 STAR 示例**

- **工作台界面与运行事实分离**：为 CRM 智能工作台建立以 Run 为单位的交互与状态呈现，将任务、工具观察、提案和评估关联到持久执行记录，便于销售复核某次分析的输入范围与结果来源。

**使用边界**：每次发送创建独立 Run；不能写成自动多轮上下文或任意 ChatGPT 式连续会话

**源码证据**：E51 `app/api/v1/ai/workbench/runs/route.ts`；E22 `lib/ai/agents/workbench-start-job.ts`；E35 `lib/ai/evals/evaluate-run.ts`

**面试追问**

- 页面里连续两条消息是同一个 Run 吗？
- 重新打开历史记录是否再次调用模型？

### FS07 · 风险派生状态与业务编辑隔离

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：客户沉默需后台主动发现，周期风险刷新若更新线索主表，会使看板抖动并使正在拖拽的乐观锁失效。

**决策与取舍**：独立持久化风险派生状态，按阶段窗口和预约/跟进事实分类，仅在档位变化时写入。。独立持久化风险派生状态，按阶段窗口和预约/跟进事实分类，仅在档位变化时写入。

**实现机制**：classifyRisk 接收时钟、阶段窗口与预约保护；observaTravessias 仅更新 crm_lead_risk_states，跳过未变化档位且不写 crm_leads。sinceDoBucket 记录阈值越过时刻并封顶当前时间，detected_at 由数据库时钟赋值；单行写入失败计数记录后继续处理。

**工程结果**：后台观察有独立状态依据，风险刷新与销售编辑版本隔离，风险持续时长具有业务含义。

**项目级 STAR 示例**

- **风险派生状态与业务编辑隔离**：为持续沉默的客户建立后台风险观察：按阶段预期时长、跟进和预约状态分类，将风险单独持久化且仅在档位变化时写入，避免周期刷新触碰线索编辑版本；区分风险开始与检测时刻，并隔离单条写入失败，使风险提示与销售操作保持一致。

**使用边界**：静态机制证据，未运行 worker 或界面；风险是规则分类，不是预测模型，提案出生不等于客户已被触达。源码注释中的事故与数量不能当作本人量化成果。

**源码证据**：E108 `lib/leads/risk-radar.ts`；E109 `lib/leads/risk-worker.ts`；E110 `lib/leads/risk-since.ts`；E111 `supabase/migrations/20260725080000_0078_estado_de_risco_do_negocio.sql`

**CodeWiki 导航**：19-ke-hu-360-xian-suo-lian-xi-ren-hu-dong-shi-jian-xian-yu-feng-xian-lei-da-ping-fen.md、20-ri-cheng-yu-yu-yue-ri-li-tong-bu-shi-duan-ji-suan-ti-xing-yu-lian-jie-jian-kang.md

**独立价值**：FS01 处理用户写冲突，本条处理后台派生刷新避免制造冲突。

相邻候选：FS01、FS08；合并或替换时避免重复同一故事。

**面试追问**

- 后台刷新为何不更新 crm_leads.updated_at？
- since 与 detected_at 分别回答什么？
- 单行失败为什么既不能中断整批也不能静默？

### FS08 · 可引用评分与稳定分档

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：销售需要理解分值依据；无信号显示 0、独立生成解释、阈值附近频繁变色均会误导。

**决策与取舍**：确定性公式同时产生分值、说明和来源，无足够内容或引用则拒绝评分，用迟滞稳定分档。。确定性公式同时产生分值、说明和来源，无足够内容或引用则拒绝评分，用迟滞稳定分档。

**实现机制**：calculaScore 读取承诺、异议、BANT 与共享风险分类，要求开放线索、实质信号和实际参与计算的 checkpoint 锚点；结构化 factors 含分值、理由与来源，展示截断时汇总剩余分值并说明 clamp。resolveBand 逐级跨越迟滞边界；recalculaScoreDoLead 清除失去依据的旧分值，独立表保留依据与档位开始时刻。

**工程结果**：分值可沿因子追问并重建，无依据保持缺失语义，边界附近的分档保留连续性。

**项目级 STAR 示例**

- **可引用评分与稳定分档**：将客户评分改为带来源的因子计算：让分值、解释和引用由同一组贡献项产生，无足够信号或可引用依据时清除旧分值；用逐级迟滞规则稳定冷暖分档，减少边界波动造成的状态跳变，使销售能够追问每一项评分依据。

**使用边界**：公式与阈值是产品约定，未做预测校准，不能称成交概率准确率提升；本轮没有运行计算、数据库约束或 UI。checkpoint 不代表所有资格字段具有同类来源。

**源码证据**：E112 `lib/leads/score-formula.ts`；E113 `lib/leads/score-writer.ts`；E114 `lib/kanban/score-band.ts`；E115 `supabase/migrations/20260725070000_0077_evidencia_do_score_uma_fonte_so.sql`

**CodeWiki 导航**：19-ke-hu-360-xian-suo-lian-xi-ren-hu-dong-shi-jian-xian-yu-feng-xian-lei-da-ping-fen.md

**独立价值**：证明可解释计算、缺失语义与档位稳定性，不重复风险分类。

相邻候选：FS07、AG07；合并或替换时避免重复同一故事。

**面试追问**

- 为什么缺失不能用零分替代？
- 截断因子展示如何保持算式可重建？
- 从热档大幅下降时，迟滞为何逐级跨边界？

### FS09 · 固定预约网格与保守占用

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：同一会议表示为预约或封锁不能改变全天网格；外部日历停止同步不能使已有占用突然可约。

**决策与取舍**：按已发布工作窗口固定生成网格，将封锁和预约统一视为碰撞对象，把保留占用与过期告知分开。。按已发布工作窗口固定生成网格，将封锁和预约统一视为碰撞对象，把保留占用与过期告知分开。

**实现机制**：horariosLivres 接收 now/timezone，合并重叠/相邻窗口，可用例外替换基础窗口；窗口起点固定，候选时段按自身前后 buffer 与预约/不可用例外碰撞。ocupadosDoDono 对 pending/tentative/未知状态保守占用，失联连接保留最后已知事件并返回 fontesDefasadas；agendaExternaNuncaLida 区分未接日历与已接但从未同步。

**工程结果**：同一业务占用具有一致的网格和 buffer 语义，未知同步状态不被归一化为完全空闲，并保留可展示信号。

**开源接入**：Supabase

**项目级 STAR 示例**

- **固定预约网格与保守占用**：针对预约与临时封锁改变时段网格、日历失联误报空闲的问题，以已发布窗口固定生成预约时段，将封锁与会议统一纳入带 buffer 的碰撞检查；保留未确认预约及失联日历的已知占用，并单独暴露过期与从未同步状态，让可约结果与界面提示共享明确语义。

**使用边界**：只证明生成和占用判定，不宣称跨系统原子预约或彻底杜绝重复预约；未联调 Google、并发预约或 UI。当前不支持跨午夜窗口。主动 disconnected 不同于系统失效状态，不能称所有断开均占用。

**源码证据**：E116 `lib/agenda/horarios-livres.ts`；E117 `lib/agenda/ocupados.ts`

**CodeWiki 导航**：20-ri-cheng-yu-yu-yue-ri-li-tong-bu-shi-duan-ji-suan-ti-xing-yu-lian-jie-jian-kang.md

**独立价值**：独立时间与外部状态一致性问题，不拼入提醒、OAuth 等全功能列表。

相邻候选：FS04、FS07；合并或替换时避免重复同一故事。

**面试追问**

- 封锁为何不应切断窗口再生成网格？
- 不对称 buffer 应扩大谁？
- 有连接但从未同步，与没有连接为何不等价？

### FS10 · 声明式扩展的版本与组织激活协议

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：第三方包不能自由导航到凭据入口；下载、全局切换与组织开关并发时，授权和状态依据必须明确。

**决策与取舍**：包仅提供无代码/SQL 的声明，由宿主封闭能力映射执行；区分全局安装与组织激活，以两阶段收据、摘要和 revision 管理切换。。包仅提供无代码/SQL 的声明，由宿主封闭能力映射执行；区分全局安装与组织激活，以两阶段收据、摘要和 revision 管理切换。

**实现机制**：PORTA_DA_CAPACIDADE 映射固定目的地与 permission。prepare 存 entry 和前置 revision，下载校验后 finish 复核字节/hash/manifest、目录 revision/digest 和安装版本。重放校验原操作 artifact。configure 的 FOR SHARE 与切换/移除串行化，绑定 revision 防覆盖；X-Expected-Organization-Id 只作旧标签页前置条件，权威组织仍来自服务端。

**工程结果**：包准入、版本转换与租户激活成为有指纹和结果的操作协议。

**项目级 STAR 示例**

- **声明式扩展的版本与组织激活协议**：为 CRM 声明式扩展设计受控安装与激活：用宿主固定能力映射约束包可达入口，以目录快照、字节摘要和版本前置条件完成准备与提交；将全局版本切换和组织开关分离，并通过收据重放及数据库锁协调并发操作，保留可追溯的转换依据。

**使用边界**：不是可执行插件沙箱、任意代码市场或完整 SDK；扩展 revert 是一步历史指针交换，不是 CRM 自动回滚。权限改变时需拒绝切换。本轮未运行并发/数据库测试或真实下载。

**源码证据**：E118 `lib/extensions/capacidades.ts`；E119 `lib/extensions/service.ts`；E120 `supabase/migrations/20260917120000_0271_extensoes_declarativas.sql`；E121 `supabase/migrations/20260918011500_0282_extensoes_perfil_v2.sql`；E122 `lib/extensions/http.ts`

**CodeWiki 导航**：22-sheng-ming-shi-kuo-zhan-mu-lu-zhun-ru-ban-ben-qie-huan-zu-zhi-ji-ji-huo-yu-shen-ji.md、9-zu-hu-ge-chi-ti-xi-organization_id-rls-fu-zhu-han-shu-yu-fu-wu-duan-yue-quan-fang-xian.md、10-rest-api-qi-yue-ban-ben-hua-lu-jing-shuang-zhong-jian-quan-mi-deng-jian-yu-cuo-wu-ma.md

**独立价值**：外部声明准入和租户生命周期协议，与 Agent 发布、跟进版本、供应商接入不同。

相邻候选：BA02；合并或替换时避免重复同一故事。

**面试追问**

- /app/ 开头的任意 href 为何仍不安全？
- 下载期间目录改变，谁拥有发布权？
- 重放为何比较原 artifact 而非当前指针？
- FOR SHARE 防止什么激活/移除竞态？

## 部署与交付：5 个候选

### BE08 · 自托管迁移与可重复验证

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：应用更新需要同时维护数据库结构和已存在业务数据

**决策与取舍**：版本化迁移与 baseline 配合验证。从实际源码和用户决策补充；不可从用到某库推断做过架构设计

**实现机制**：迁移脚本、schema baseline、数据库不变量与带数据升级测试

**工程结果**：形成可复核的升级准备流程

**项目级 STAR 示例**

- **自托管迁移与可重复验证**：针对 CRM 自托管更新的数据库演进需求，维护版本化迁移与 baseline，并通过数据库不变量及带数据升级验证检查结构变化，避免将开发环境可用直接等同于部署完成。

**使用边界**：历史升级报告不是本次部署；不写零停机、多数据库全兼容或备份恢复已演练

**源码证据**：E47 `scripts/db-migrate.sh`；E50 `docs/testing/system-acceptance-fixes-2026-10-03.md`

**面试追问**

- 新增迁移为何不能直接改已应用旧文件？
- baseline 和迁移历史为什么都需要？

### OP01 · Docker 产物与服务运行边界

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：Web 交互、Agent 长任务和定时调度需要不同进程生命周期，部署依赖不能混同

**决策与取舍**：分离应用与后台镜像及 Compose 服务，用进程级探针和重启策略承接部署。分离应用与后台镜像及 Compose 服务，用进程级探针和重启策略承接部署，以增加显式契约与检查换取可审查性

**实现机制**：应用多阶段打包 Next standalone、资源与 PDF 依赖，runner 非 root；独立 TSX Worker 镜像；生产 Compose 划分 app/worker/scheduler 并配置资源与探针

**工程结果**：形成可分别启动和检查的部署产物与服务边界

**项目级 STAR 示例**

- **Docker 产物与服务运行边界**：针对Web 交互、Agent 长任务和定时调度需要不同进程生命周期，部署依赖不能混同，分离应用与后台镜像及 Compose 服务，用进程级探针和重启策略承接部署，基于应用多阶段打包 Next standalone、资源与 PDF 依赖，runner 非 root；独立 TSX Worker 镜像；生产 Compose 划分 app/worker/scheduler 并配置资源与探针，形成可分别启动和检查的部署产物与服务边界。

**使用边界**：Worker 镜像不是多阶段且未设非 root USER；应用 TCP 探针不是业务健康；未构建或上线验收

**源码证据**：E62 `Dockerfile`；E63 `Dockerfile.worker`；E64 `docker-compose.prod.yml`

相邻候选：AR01；合并或替换时避免重复同一故事。

**面试追问**

- 分离应用与后台镜像及 Compose 服务，用进程级探针和重启策略承接部署 的关键取舍是什么？
- 如何证明 形成可分别启动和检查的部署产物与服务边界，哪些失败仍需验收？

### OP02 · 版本更新与部署检查流程

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：CRM 数据 schema 与应用版本关联，更新失败可能留下服务和数据状态不一致

**决策与取舍**：用显式版本、备份和 schema 顺序组织更新，把检查失败暴露给操作者。用显式版本、备份和 schema 顺序组织更新，把检查失败暴露给操作者，以增加显式契约与检查换取可审查性

**实现机制**：更新脚本检查版本与工作区、默认备份、先更新 schema 再拉取/构建服务，等待应用健康并报告结果；提供独立备份/恢复脚本

**工程结果**：形成可检查的版本更新与故障反馈路径，使上线动作有明确前置条件

**项目级 STAR 示例**

- **版本更新与部署检查流程**：针对CRM 数据 schema 与应用版本关联，更新失败可能留下服务和数据状态不一致，用显式版本、备份和 schema 顺序组织更新，把检查失败暴露给操作者，基于更新脚本检查版本与工作区、默认备份、先更新 schema 再拉取/构建服务，等待应用健康并报告结果；提供独立备份/恢复脚本，形成可检查的版本更新与故障反馈路径，使上线动作有明确前置条件。

**使用边界**：交互继续或 --skip-backup 可跳过默认保护；不是原子部署、零停机或自动回滚；本次未执行上线/备份恢复

**源码证据**：E67 `hostgator-setup-kit/update.sh`；E68 `hostgator-setup-kit/_common.sh`；E69 `hostgator-setup-kit/backup.sh`；E70 `hostgator-setup-kit/restore.sh`；E71 `hostgator-setup-kit/healthcheck.sh`

相邻候选：OP01；合并或替换时避免重复同一故事。

**面试追问**

- 用显式版本、备份和 schema 顺序组织更新，把检查失败暴露给操作者 的关键取舍是什么？
- 如何证明 形成可检查的版本更新与故障反馈路径，使上线动作有明确前置条件，哪些失败仍需验收？

### OP03 · CI 检查、人工发布与版本来源

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：代码检查、镜像验证、版本准备和部署分别证明不同事实，Wiki 的旧自动发布链会夸大当前能力。

**决策与取舍**：以触发器和 job 条件判断可达发布链；用操作员影响生成版本声明。。区分持续检查、PR 镜像构建和人工触发发布，用聚合状态判定门禁，以增加显式契约与检查换取可审查性

**实现机制**：publish-image.yml 仅 PR 和 workflow_dispatch；PR 不进入 build-and-push，人工触发可发布四类镜像。APP_VERSION 按 tag 或短 SHA 注入。release.yml 仅人工触发并开 release PR；cortar-tag 的 push 条件在当前触发器下不可达。calcularBump 将对已有安装无影响、增加能力、要求操作三种影响映射为 patch/minor/major，CLI 默认预览，显式参数才写入。

**工程结果**：为交付检查、人工发布与升级提示提供可检查的定义和版本依据；未证明链路已运行。

**开源接入**：GitHub Actions、Docker

**项目级 STAR 示例**

- **CI 检查、人工发布与版本来源**：将持续检查、PR 镜像验证和人工发布分开，为部署镜像注入版本或提交标识，并按对既有安装的影响生成版本变更与升级提示，使交付门禁和操作员发布决策具有明确依据。

**使用边界**：流水线定义为静态证据；本次未运行；不是每次提交自动生产部署；镜像启动不等于真实业务健康
本轮未执行 CI、构建、推送、版本切割或上线；PR 不推送镜像。release.yml 的 push-only 打标签及后续核验在现有触发器下不可达，不能声称合并自动打标签、自动推镜像或自动生产部署。tag 来源检查应限定到实际条件路径。

**源码证据**：E65 `.github/workflows/ci.yml`；E66 `.github/workflows/publish-image.yml`；E105 `.github/workflows/release.yml`；E106 `lib/release/fragmento.ts`；E107 `scripts/cortar-release.ts`

**CodeWiki 导航**：7-nei-zhi-zhu-shou-ji-neng-yu-gong-xian-liu-cheng-fa-bu-qie-ban-liu-cheng.md、5-zi-tuo-guan-an-zhuang-tao-jian-install-sh-update-sh-yu-jian-kang-jian-cha.md

**独立价值**：补充可达性及发布来源，不为旧自动化链另造成果。

相邻候选：OP01、OP02、OP04；合并或替换时避免重复同一故事。

**面试追问**

- PR、dispatch 与 push/tag 各会进入哪些可达 job？
- 版本号、提交标识与制品摘要分别证明什么？
- 为什么版本输入采用操作员影响？

### OP04 · 共存部署的拓扑与所有权预检

适合方向：AI 全栈；个人归因：待确认。

**场景与问题**：用户已有代理或另一仓库树创建的同名 Compose 项目，端口检查和目录锁不足以防误操作。

**决策与取舍**：按 Docker 元数据识别项目所有者与代理拓扑，操作容器前拒绝其他有效树，读取应用总体健康状态。。按 Docker 元数据识别项目所有者与代理拓扑，操作容器前拒绝其他有效树，读取应用总体健康状态。

**实现机制**：读取 project/working_dir labels 并检查树仍有效，显式接管才绕过拒绝；decide_proxy 区分重跑、Traefik 和冲突。网络检查只创建本项目保留网络，核对 bridge/attachable overlay。app_health_probe/wait_app_healthy 解析 data.status，接受 healthy/degraded，不用单个可选检查 ok 推断总体健康。

**工程结果**：触碰共享容器前具有拓扑和所有权前提，交付反馈区分容器启动与应用报告可用状态。

**开源接入**：Docker、Traefik

**项目级 STAR 示例**

- **共存部署的拓扑与所有权预检**：针对自托管环境已有代理和同名 Compose 项目冲突，建立基于 Docker 元数据的安装预检：识别容器所属仓库树与代理网络，拒绝误接管另一份有效安装；统一解析应用总体健康状态，避免以容器启动或局部检查成功作为交付完成依据。

**使用边界**：静态脚本证据，未运行 Docker、安装、更新或上线。显式接管可越过拒绝；degraded 允许可选服务未配置，不保证业务健康。不是原子部署、零停机或自动回滚。

**源码证据**：E68 `hostgator-setup-kit/_common.sh`；E123 `hostgator-setup-kit/install.sh`

**CodeWiki 导航**：5-zi-tuo-guan-an-zhuang-tao-jian-install-sh-update-sh-yu-jian-kang-jian-cha.md

**独立价值**：OP01 说明布局，OP02 说明更新顺序，本条说明与用户既有基础设施共存时的操作边界。

相邻候选：OP01、OP02、OP03；合并或替换时避免重复同一故事。

**面试追问**

- 目录 flock 为何不能阻止同名项目冲突？
- 何时可以创建代理网络？
- 子检查 ok 而总体 unhealthy 能否判成功？

---
name: ai-native-crm-resume-skill
description: 为 AI Native CRM 提炼 Agent 与后端架构的高价值求职亮点，按业务约束、设计取舍、执行机制与证据编排项目经历，并准备源码面试；仅输出纯 Agent 和 AI 全栈两个方向。适用于该 CRM 项目的求职表达，不用于实现 CRM 功能或把规划当已交付能力。
---

# AI Native CRM Resume Skill

默认产出只有 **纯 Agent** 与 **AI 全栈** 两个方向。纯 Agent 按 **数据层 → Harness 层 → Evo 层** 组织，AI 全栈保留三层核心，再增加产品交互、Docker 与部署发布。后端能力是支撑三层和交付的技术素材，不是第三个简历方向。价值优先放在职责分层、状态与权限、不变量、失败语义、上下文权威和验证闭环，不放在页面/CRUD 数量或依赖清单。前端用于证明完整产品交付，按岗位和实际贡献决定权重。

沿用 Folio 的“要点库 → JD/篇幅/贡献筛选 → 完整项目经历 → 源码面试追问”方法。要点库是主交付与持续维护的事实源，简历是它的选点视图；不能用两份样例替代库的建设。先读 [候选库](references/crm-candidate-library.md) 与 [架构优先级](references/architecture-priorities.md)，再按证据和个人贡献组合设计决策。

用户要求从 CodeWiki 扩充时，按 [CodeWiki 要点挖掘](references/codewiki-enrichment.md) 从目录定位问题、回到固定提交检查实现与消费者，再增强旧 ID 或加入独立新候选。CodeWiki 是生成的导航材料，其泛化保证和历史数字不直接升级为技术 Claim。

外置记忆、知识与观测评测是项目的重要组成：选到 Mem0、WeKnora、Langfuse 接入点时，正文显式写项目名、接入职责以及 CRM 自己实现的契约，不将它们隐去成“外部服务”，也不只列品牌。详见 [开源服务接入与表达](references/open-source-integrations.md)。

## 先确定这次任务

- 用户只想先看亮点：从要点库按数据、Harness、Evo 展示互补能力，全栈再补产品与交付；用户明确要求库时交付分组要点库，不以通用功能清单代替
- 发掘或审查亮点：读 [架构优先级](references/architecture-priorities.md)、[候选库](references/crm-candidate-library.md)及 [单条与整稿标准](references/writing-and-selection.md)，按源码继续补充稳定 ID
- 写项目经历：必须先读 [STAR 成稿规范](references/star-bullet-writing.md)与[岗位定位](references/role-positioning.md)，再按 JD、版面和贡献选互补候选；缺 JD 时按纯 Agent 三层的假设继续出项目级草稿，不默认回到功能盘点
- 核实实现/结果：读 [状态与边界](references/implementation-boundaries.md)、[证据协议](references/evidence-protocol.md)，用 [源码导航](references/source-map.md)复核
- 面试准备：从已选 bullet 进入 [源码追问](references/interview-playbook.md)，按需复制 [会话模板](assets/interview-session-template.json)
- 更新源码基线或出正式终稿：读 [验证流程](references/validation.md)，运行结构校验和证据 hash 检查

只完成用户要求的模式。候选数量和成稿条数由岗位、篇幅与个人能力决定，不设固定主题配额或“必须五条”。不默认输出整包中间材料。

## 项目签名：跨境客户经营 × 可审查执行

用户指定的目标场景是跨境商家：WhatsApp 负责外部客户沟通，飞书服务内部同事协作。围绕客户/线索、会话、商机、跟进、内部事实和动作批准形成叙事。该场景是项目定位，不是已经服务多少商家、已有生产客户或覆盖完整跨境业务的证据。

先让读者知道：什么人在做什么工作、资料分散或并发/异步带来什么难题、系统在哪个具体环节减少不确定性。每条核心 bullet 按需建立以下因果链：

> 业务约束 → 架构决策与取舍 → 关键机制/不变量 → 失败边界与可验证结果

两个方向共用业务主线与以下三层，层次不是 bullet 条数配额：

- **数据层**：CRM 事实、MCP 工具契约、授权知识与来源版本；说明怎样为模型提供可信可调用的数据。CLI 只有具体数据适配入口有证据才写，本基线未核实 Agent 数据 CLI，不把运维 shell 充作数据 CLI。
- **Harness 层**：Pi 循环、权限与工具副作用、上下文/记忆、受限协作、Worker 与状态恢复；说明任务如何受控推进。
- **Evo 层**：Trace、确定性 Eval、语义 Judge 与失败样本回归，为人工修正资料、Skill 或流程提供依据。没有自动训练、自动优化 Prompt 或在线自发布的证据。
- **AI 全栈增量**：在以上三层之外选可观察工作台、交互一致性、Docker 服务边界和部署/发布检查。先读 [部署与交付证据](references/deployment-and-delivery.md)。“Cycle”暂按 CI/CD 解读；流水线检查、人工触发镜像发布和实际生产部署分别举证。

不要把“Next.js + PostgreSQL + Pi + MCP”当项目叙事，也不要只写“自动维护客户、提升销售效率”。内部类名、函数名和 SQL 表名通常留在证据/面试层；正文保留解释机制所需的行业术语。

## 使用前必须保留的事实边界

[项目模型](assets/crm-project-model.json)与[实现状态账本](assets/implementation-state-ledger.json)描述本包基线；[证据账本](assets/evidence-ledger.json)和 [候选 JSON](assets/candidate-bank.json)是可更新事实源。基线为 2026-10-04 核查的私有 main `679e09e80878dff7b1c79b8537317b2b9e355331`，不代表未来状态。

1. 代码存在、调用方接通、测试存在、本次测试通过、合成演示、真实集成和生产业务验收分别记录；不得逐层自动升级
2. WhatsApp 对客与飞书对内不是同类渠道。飞书已有绑定、验签、加密 inbox/outbox、Worker 与受限续跑代码，真实企业应用端到端未验收；不要写成已经上线的全渠道平台、飞书卡片审批或完整 OA
3. 普通 Workbench start/resume 的回复候选目前为空，不能从“有 send 消费器/审批表/草稿文本”推断普通 Workbench 已闭合审批发送。辅助 CRM 回复发送路径要单独举证
4. 聊天界面每次发送是独立 Run；持久 Run 不等于自动多轮上下文。按客户串行只适用于带客户标识的队列作业，普通 Workbench 默认按 job 分 lane；租约前置检查不等于所有业务写入的原子 fence。恢复不等于远端 exactly-once；after-turn 预算不等于不可超出的 provider 硬上限
5. SQL 是人工确认客户事实的权威来源，Mem0 是可选投影/排序；组织发布政策、服务 checkpoint、客户偏好与公司 Wiki 不能互换。知识引用并不批准商业报价
6. 历史真实模型联调使用本机合成资料；记忆样本 completed、Judge 92、总评 89/needs_review，多 Agent 样本总评 79/needs_review、Judge 80。它们不是效果提升指标、当前在线状态或生产验收。静态 demo 是 fixture/录制
7. 仓库包含继承代码。仓库所有权、提交作者、测试文件数量都不能直接证明用户亲自设计/实现了全部能力

## 两层质量门禁

成稿采用“业务项目名 → 项目背景与用途 → 加粗能力领句 + STAR 正文”。背景要说明目标用户、分散信息或业务冲突、系统承接的任务链与交付物；不能只写架构范围。每条用 `**能力与业务对象**：正文`，内部记录场景、任务/问题、技术动作和可核验结果，正文连续表达，不显示 S/T/A/R。具体要求见 [STAR 成稿规范](references/star-bullet-writing.md)。

单条审查：必须能回答关键架构决策、为什么这么选、保证什么不变量、何时会失败、用什么证据说明。库名/SDK 接入本身不构成强点。按业务问题与设计决策选择 AR/BA 架构点或 DL/AG/BE/FS/OP 具体能力，不能只按 ID 或优先级机械取前 N。主候选与细项用于替换或追问，不重复同一故事。来源与限定条件匹配；不同问题可以保留相似机制，不为数量拆字段或同义改写。

整稿审查：连续阅读标题、简介和所有 bullets，能回答“面向谁、解决什么、做了哪一段、请求怎样变成结果、为什么可信、为什么适合这个岗位”。先叙事再选点，不按评级机械取前 N。缺连接时补简介或换低增量 bullet；完整项目稿（scope_kind=whole_project）需要保留数据、Harness、Evo 三层；全栈完整稿还需交付增量。仅负责子模块时用 subsystem 与 declared_scope 明确范围，不强加未做过的层。

做两个遮词检查：去掉“跨境/CRM/WhatsApp”仍像任意平台，补真实业务约束；去掉技术词只剩“提升效率”，补机制与结果。边界解释放审查附注和面试材料，正式正文选证据充分的优势，不把漏洞清单塞进简历。

## 贡献与数字门禁

- 项目技术事实与个人贡献分别举证。“参与”也需要确认；未知时继续交付明确标记的项目级草稿，不写“我独立”“主导”“从零”或暗示覆盖整个平台
- 正式版每条 bullet 都必须有技术 Claim 和用户明确确认的个人贡献 Claim；简介的范围也不能超出归因。用 [贡献确认模板](assets/ownership-confirmation-template.json)记录原话、来源、日期及具体范围
- 提问只针对入选内容，例如“执行分层、SQL 队列租约、记忆权威这三部分，哪些是你亲自设计/实现/修改，哪些继承？”不要为未选整个平台做冗长调查
- 无指标可写可复核工程能力。数字必须有原始记录、测量方法、环境、时间与比较基线；测试数、配置上限、Judge 单次分数不能包装成转化率、吞吐提升或商业影响

## 交付约定

可贴正文仅包含业务项目名、项目背景与带加粗能力领句的连贯 bullets；技术名自然写进实现方案，不单列技术栈。贡献/验证限制放正文外。选点记录保存 selection_lens、architecture_axes、candidate_ids、claim_ids、ownership_claim_ids、narrative_role、summary_title、agent_layer、scope_kind、declared_scope、star_semantics、dominant_signal、implementation_anchors 和最终正文；替换任何一条时重新审查背景、范围和质量承诺。

只要成稿时直接交付要求的版本，内部 STAR 记录与候选教学解释用于审查，不强制先展示候选菜单。业务与技术必须双锚定；框架接入不能代替问题定位，工程结果不能升级为未经测量的业务收益。未确认个人贡献仍可用“构建、拆分、实现”等动作描述项目实现，在正文外标明项目级草稿。

[AI 全栈](samples/fullstack-project-draft.md)与[纯 Agent](samples/agent-project-draft.md)仅是归因待确认的项目级示例，不是固定菜单。正式版可完全重写，不必使用示例措辞。

校验器只证明结构与证据引用可检查，不证明语言语义或个人贡献真实。交付前读 [验证流程](references/validation.md)。本 Skill 不自动运行 CRM、不花费模型额度、不发消息、不安装依赖、不安装自身、不改仓库或用户配置；这些动作需要独立任务授权。

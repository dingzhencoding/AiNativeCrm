# STAR Bullet Writing Contract

STAR 是内容检查框架，不是固定句子模板。每条候选先分别记录 `star_semantics.situation / task / action / result`，确保背景、目标、行动和结果均有事实支撑；渲染时不得强制按 S→T→A→R 排列，也不得打印 `S/T/A/R` 标签或拆成四段。

## 1. 先确定主卖点

写正文前必须填写 `dominant_signal`，再按主卖点选择信息顺序。禁止先套“面对问题，负责建设；通过 A，以 B，再 C，使 D”后再替换同义词。

| `dominant_signal` | 适用内容 | 推荐信息骨架 |
| --- | --- | --- |
| `artifact` | Prompt Loader、Memory、Tool Registry、MCP Hub | Artifact → 核心机制 → 结果 |
| `architecture_decision` | 权限下沉、隔离、存储模型、边界取舍 | 技术决策 → 取舍或边界 → 结果 |
| `failure_handling` | Runtime、重试、恢复、状态机 | 故障 → 状态或诊断 → 修复 → 恢复语义 |
| `verification` | Eval、Trace、Benchmark、契约测试 | 故障或样例注入 → 断言 → 回归门禁 |
| `workflow` | 金融、电商、工业、法律、会计流程 | 领域对象建模 → Agent 链路 → 决策或交付 |
| `measurable_result` | 已有可信指标或明确覆盖结果 | 结果 → 关键动作 → 技术原因 |

这些是表达策略，不是六套填空模板。句子的主干应由具体工程动词构成，例如拆分、装配、注册、注入、持久化、冻结、恢复、断言、阻断，而不是由“通过、以、再、最终”串联。

## 2. 双版本输出

每条候选同时生成两种正文，使用同一个黑体摘要：

- `teaching_bullet`：候选菜单展示版。必须保留来源要点的完整关键机制、至少 2 个实现锚点、至少 3 步机制链、技术取舍、失败路径、验证链和结果/边界，帮助用户真正吃透项目并准备面试；不得把长 Resume Point 压成通用占位句。
- `resume_bullet`：可贴简历版。执行一次“主命题提纯”，但仍须保留决定工程语义的关键状态、协议、门禁和结果/边界；不是机械截短教学版，也不能以版面为理由删掉失败与恢复语义。

两版都必须是一段连续自然语言，都以 `**summary_title**` 开头，都要能由内部 `star_semantics` 回填四要素，但四要素可以按主卖点重新排序。

每条候选还必须声明 `source_fidelity.source_facts` 与 `source_fidelity.resume_facts`。前者逐项出现在 Teaching，后者逐项出现在 Resume，且必须是适配器 Resume Point 中可定位的原始事实。Teaching 不得与 Resume 相同，当前确定性门禁要求 Teaching 至少 180 个字符、Resume 至少 120 个字符且 Teaching 比 Resume 多至少 40 个字符；长度只是防退化下限，不是写作目标。

## 3. 六种表达策略示例

### Artifact 驱动

> **Prompt Loader** 用 PromptPlan 将身份、规则、工具和历史拆成可追踪上下文块，结合 Context Budget 预估 token 并按优先级裁剪；必选规则缺失时阻断初始化，让每轮 Prompt 的来源和裁剪结果可复核。

### 技术决策驱动

> **Tool Guard Harness** 将写操作权限从 Prompt 下沉到 PreToolUse：Permission Mode 判定策略，Hook 校验调用参数，并把 ask、allow、deny 写入 Session Event，阻止文本声明绕过人工确认。

### 故障驱动

> **Runtime State Ledger** 针对发送成功但回执丢失的模糊失败，将 Inbox、Turn、Outbox 和 StreamingCard 拆成独立持久化状态；`sending` 后异常进入 `uncertain` 并冻结自动重试，由人工裁决外部副作用是否已经发生。

### 验证驱动

> **Runtime Recovery Eval** 注入 Runner 退出、网络超时和重复投递三类故障，以状态账本快照断言迁移，并在重启后检查未完成 Turn 的恢复结果，将可靠性语义固化为回归门禁。

### 场景链路驱动

> **Finance MCP Hub** 将财报、公告、研报和内部数据描述为 Finance Source Config，由 ServerBuilder 解析连接方式、Credential Store 注入授权并注册为研究 Session 的查询 Tool；新增数据源只需补充 Adapter，无需修改 Agent Loop。

### 结果驱动

只有存在可信数字、测试覆盖或明确阻断对象时使用。先写“覆盖了什么、阻断了什么、把故障定位到哪一层”，再解释支撑结果的关键机制；不得编造效率、准确率或生产指标。

## 4. 项目级组合约束

选择 4–6 条成稿时同时检查：

- 以“面对、针对、围绕”等问题词开头的 Bullet 最多 2 条；
- 至少 1 条 `artifact` 驱动；
- 至少 1 条 `architecture_decision` 或 `failure_handling` 驱动；
- Eval 候选必须使用 `verification`，优先写注入、构造、断言、回放、对比和门禁；
- 相邻 Bullet 不得复用相同连接词链，也不得用“面对、针对、围绕”轮换伪装多样性；
- 黑体摘要已经说明“是什么”，正文直接进入工作原理、技术决策、失败处理或验证动作，不重复释义摘要。

## 5. 内容底线

`star_semantics` 的结果可以是具体 Artifact、状态门禁、覆盖的 Failure Mode、通过的测试、显式契约、缩小后的故障定位范围或可恢复语义，不要求统一写成“使系统能够……”。正文至少出现 2 个接口、模块、Schema、状态或测试锚点。场景状态、Ownership、Claim 和证据边界放在审计区，不写进可贴简历 Bullet。

项目名和黑体摘要不得用 `/` 或 `／` 拼接分类词；正文中的 `stdin/stdout`、文件路径和协议字面量可以保留。技术名只有在解释工程机制时出现，不单列技术栈。

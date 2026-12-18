# Agent Project Model：项目经验建模规范

本规范是简历生成前的强制中间层。它先把源码事实、用户参与事实与场景设想建模为可审计的工程 Artifact，再决定哪些内容适合进入简历。`resume-points.md` 是必须完整审阅的已知能力索引，不是可随意抽样的短句库，也不是生成上限。

## 1. 固定架构分类

每个候选 Artifact 必须归入一个主层；可以记录次层，但不能用多个层掩盖定位不清。

| `agent_layer` | 典型对象 | 核心判断 |
| --- | --- | --- |
| `External Knowledge` | Adapter、CLI、MCP、Schema、知识库 | Agent 如何可靠取得外部事实与工具能力 |
| `Harness` | Tool Calling、工具面裁剪、Context Engineering、任务规划、权限回调、子代理 | 模型如何被约束、赋能和编排；简历中通常拆成 2 条，必要时 3 条独立能力 |
| `Runtime` | Agent Loop、进程/容器、超时、资源、执行协议 | Agent 如何被执行、终止、恢复和隔离 |
| `Memory` | Session、长期记忆、Case Memory、状态恢复 | 跨轮次与跨任务状态如何保存和检索 |
| `Eval` | Trace、Dataset、Benchmark、Regression Gate、Reviewer | 如何发现失败、复现行为并阻断回归 |
| `Workflow` | Domain Skill、SOP、任务分解、审批、处置闭环 | Agent 如何完成具体业务任务并守住权限边界 |

普通认证、CRUD、IPC、WebSocket、Electron 壳、构建流水线默认标为 `ordinary_infra`。只有能明确说明它直接承载 Tool Calling、Agent Loop、Runtime 隔离、状态恢复或 Eval Trace 时，才可标为 `agent_supporting` 或 `agent_core`。

## 2. Artifact Inventory 字段

每个候选项至少记录：

```yaml
id: artifact-001
agent_layer: External Knowledge | Harness | Runtime | Memory | Eval | Workflow
core_concept: 单一核心概念，例如 MCP、Tool Calling、Context Engineering、Agent Runtime、Memory、Agent Eval
problem: 要解决的具体问题
implementation: 实际实现或拟议设计
artifact: 可指认的工程产物
artifact_evidence: 源码路径、Schema、CLI 输出、Trace、Test、设计文档或用户确认
effect: 可验证对象或目标，不补造指标
ownership: owner | participated | collaborated | unknown
artifact_status: Implemented | Prototype | Scenario Extension | Design-only
scenario: base | route_id
project_source: 项目事实来源或推导依据
scope_boundary: 不能声称的能力
interview_artifact: 面试时可展示或讲解的代码、Schema、Trace、Test
agent_relevance: agent_core | agent_supporting | ordinary_infra
```

使用 `assets/agent-project-model-template.json` 作为可导出的结构；生成后运行 `scripts/validate_agent_project_model.py`，最终与 Claim 一起运行 `scripts/validate_resume_package.py`。后者交叉检查状态动词、Ownership、Artifact 引用、普通 Infra 和可贴区内部标记。验证器不能替代用户对真实经历的确认。

### 2.1 Candidate Menu 字段

Artifact Inventory 完成后，Resume 与 Scenario 模式必须建立候选菜单：

```yaml
candidate_menu:
  project_name: 不含源码品牌和斜杠的项目名
  project_intro: 一句话项目简介
  items:
    - id: candidate-001
      track: access_knowledge | harness_runtime | eval_quality
      artifact_refs: [artifact-001]
      primary_artifact_ref: artifact-001
      source_point_refs: [R01]
      source_evidence_refs: [src/example.ts::symbol, tests/example.test.ts::case]
      source_fidelity:
        source_facts: [完整来源机制事实]
        resume_facts: [终稿必须保留的状态、协议、门禁或结果]
        tradeoff: 取舍与边界
        failure_path: 失败状态或降级路径
        verification_path: 源码、测试、Trace 或命令验证链
        result_or_boundary: 结果或不可越过的边界
      agent_capability: 摘要中直接出现的 Agent 能力标签
      summary_title: 场景对象加 Agent 能力，例如研究数据 MCP Hub
      star_semantics:
        situation: 触发背景或约束
        task: 需要达成的目标
        action: 工程动作与技术决策
        result: 可验证结果或边界
      dominant_signal: artifact | architecture_decision | failure_handling | verification | workflow | measurable_result
      teaching_bullet: 候选菜单的教学展开版
      resume_bullet: 可贴简历的主命题提纯版
      implementation_anchors: [ServerBuilder, tool namespace]
      mechanism_chain: [读取来源配置, 注入凭据, 构建 MCP Server, 注册工具]
      domain_artifact: 当前场景的 Adapter、Schema、Skill、Workflow 或 Eval Case
      distinctive_mechanism: 区分本项目与其他项目的实现机制
      scenario_overlay: false
      selected: true
```

候选菜单必须有 12–18 条：`access_knowledge` 4–6 条、`harness_runtime` 5–8 条、`eval_quality` 3–4 条。MCP、CLI、API Adapter、RAG、知识库、Source、Schema、OAuth 等是可选能力，不得固化成必选组合。场景 Workflow 以 `scenario_overlay: true` 注入最相关分轨，并替换低相关候选。

每条候选只允许一个 `primary_artifact_ref`，至少记录 2 个 `implementation_anchors` 和 3 个 `mechanism_chain` 步骤。`summary_title` 必须包含可识别的 `agent_capability`，禁止用斜杠拼接两个主命题。`teaching_bullet` 与 `resume_bullet` 都要实际写出至少 2 个技术锚点。

生成候选菜单前，必须建立 `source_review`：列出适配器 `resume-points.md` 的全部编号、明确 `inventory_complete: true`，并让每条 Resume Point 至少映射一个 Artifact；确实不相关的点必须放入 `excluded_points` 并逐条写理由，不能静默遗漏。可使用 `scripts/init_source_fidelity_model.py` 创建完整初始 Inventory。

候选的 `source_point_refs` 必须被其 Artifact 支撑；`source_evidence_refs` 至少包含两个固定源码快照中真实存在的源码或测试路径。`source_fidelity` 是内容保真账本：Teaching 必须保留全部 `source_facts`、取舍、失败路径、验证链和结果/边界；Resume 可提纯，但 `resume_facts` 必须逐项保留，不能删掉决定工程语义的状态、协议、门禁和结果。验证器对归一化后的完整短语做确定性检查，不接受“意思差不多”的无来源改写。

场景候选必须同时引用一个 `scenario: base` Artifact 和一个当前 route Artifact；`domain_artifact` 写清领域增量。切换场景只替换领域绑定，不得抹掉底层 Agent 实现。

## 3. Artifact 状态与动词

| 状态 | 需要的证据 | 简历允许的措辞 |
| --- | --- | --- |
| `Implemented` | 源码、测试、交付材料或明确用户证明 | 实现、构建、落地；“上线/生产”仍需生产证据 |
| `Prototype` | 可运行原型、局部链路或实验结果 | 搭建原型、验证、打通局部链路 |
| `Scenario Extension` | 有明确基座依赖、具体接口/Schema/流程和可执行验收方案的场景扩展 | 设计并扩展、定义契约；只有已有验证记录时才写“验证” |
| `Design-only` | 只有方向或设计，缺少可执行契约、原型或验证记录 | 设计、规划、提出方案 |

状态未知时按 `Design-only` 处理。`Scenario Extension` 至少要明确 `base_dependency + scenario_increment + interface/schema/workflow + acceptance plan`；缺一则降为 `Design-only`。`Scenario Extension` 和 `Design-only` 不得使用“实现、构建、开发、部署、交付、上线、投产、投入使用、业务提升、实际降低”等完成式措辞。`Implemented` 也不自动等于生产落地。

## 4. 生成顺序

### 4.1 事实抽取

分别记录四类事实，禁止混写：

1. 项目源码事实：项目确实具备什么。
2. 用户参与事实：用户亲自做了什么、参与程度如何。
3. 场景需求事实：JD 或业务 SOP 需要什么。
4. 推导性设计：为了补齐场景而提出的新 Artifact。

### 4.2 全量来源盘点与 Architecture Mapping

先读取适配器声明的完整 Resume Point 表和固定源码快照，为每一点建立或合并 Artifact；完成 100% 审阅与映射后，才能筛选候选菜单。把源码能力和旧 R/H/RT/S 点映射到六层 Taxonomy。点号只作为证据索引，不决定最终叙事。一个普通 Infra 点若不能回答“它具体支撑了哪个 Agent 行为”，降到补充经历或审计区，但仍要在 `source_review` 留下处理结果。

### 4.3 能力缺口分析

先看目标岗位和场景需要哪些层，再比较项目已有能力。输出：

- 已有且有证据；
- 已有但用户 Ownership 待确认；
- 可由现有基座扩展；
- 纯设计缺口；
- 与岗位无关。

缺口分析不是补齐清单。不存在的能力不得为了 Coverage 而虚构。

### 4.4 动态场景 Artifact 推导

场景模式从业务 SOP 反推工程产物，至少检查以下候选类别，但只保留对当前 route 有意义的项：

- Adapter / CLI / MCP Server 或 Tool；
- Domain JSON Schema、来源与时间戳协议；
- Knowledge Base、Case Memory；
- Domain Skill / SOP、权限状态与人工审批；
- Trace Schema、Gold/Bad/Ambiguous Dataset；
- Agent Eval、Trace Benchmark、Regression Gate；
- 只读 Reviewer 或对抗复核机制。

先生成 Artifact Inventory，再与基座能力连接。不得只替换行业名或把通用 Tool Registry 攵称“金融/电商工具面”。

### 4.5 状态、Ownership 与证据门控

每个 Artifact 分别判断：

- 项目是否实现；
- 用户是否参与；
- 是否可展示代码、Schema、Trace 或 Test；
- 是否只有目标/预计效果；
- 哪些生产、指标、Owner 表述被禁止。

项目源码只能证明项目能力，不能证明用户个人 Ownership。用户选择某点表示愿意承担面试解释责任，但精确指标仍需独立来源。

### 4.6 三板斧候选菜单

六层 Taxonomy 用于内部判断，向用户展示时压缩为三条可选能力分轨：

1. **能力与知识接入**：从 External Knowledge、Memory 和相关 Workflow 生成 4–6 条。
2. **Agent Harness 与 Runtime**：从 Harness、Runtime、Memory 生成 5–8 条，拆开 Tool Calling、Context Engineering、Session、Memory、权限、Agent Loop、隔离执行与恢复机制。
3. **Agent Eval 与质量保障**：从 Eval 和相关 Workflow 生成 3–4 条，拆开 Trace、Dataset、Benchmark、Failure Mode、Regression Gate、Reviewer 与契约测试。

先展示完整候选菜单，再由用户选择；用户没有指定时，根据目标岗位、场景、证据和差异化自动选择 4–6 条。自动成稿至少选 1 条能力与知识接入、2–3 条 Harness 或 Runtime、1 条 Eval；其余名额由场景 Workflow 或项目最强差异点补充。

两条候选若共享同一问题、同一主要 Artifact 和同一结果，应合并或重写，不得靠近义摘要凑数。

### 4.7 场景与技术双锚点

场景 Bullet 必须同时说清业务数据、SOP、权限或 Failure Mode 以及领域 Artifact，并指出它落在 Agent 系统的哪项能力、经过哪些接口、加载、注册、状态或评测机制。只有场景没有 Agent 实现，或只有平台没有场景落点，都判定失败。

固定的是信息密度，不是语序。Artifact 可从工作原理起笔，权限与隔离可从架构取舍起笔，Runtime 可从模糊失败和状态迁移起笔，Eval 必须优先写样例构造、故障注入和断言。禁止先套“面对—负责—通过—最终”再替换同义词。

### 4.8 Coverage Check

对最终至少 4 条候选 Bullet 检查以下能力面；4 条是下限，不是要求所有项目固定同数：

- Knowledge / Tool 接入；
- Harness：至少覆盖 2 条独立表达，优先分别检查 Tool Calling / 工具面、Context Engineering / 任务规划；有证据时可加入权限拦截、审批恢复或子代理编排第 3 条；
- Runtime 或 Memory；
- Eval；
- 场景 Workflow（仅场景模式强相关）。

输出 `covered / weak / absent / not_applicable`。Coverage 用于发现叙事缺口，不要求强行覆盖六层。基础模式没有领域 Workflow 时可标 `not_applicable`。

### 4.9 竞争力排序

按以下顺序综合排序，不用句式正则代替判断：

1. 与目标 Agent 岗的核心能力命中度；
2. 工程 Artifact 的具体程度；
3. 技术辨识度；
4. 证据与 Ownership 强度；
5. 与同类候选人的差异化；
6. Bullet 之间的能力覆盖与去重。

`ordinary_infra` 默认不能占核心 Bullet；只有目标岗位明确需要，或它是 Agent 主链不可替代的承重能力时才进入。

## 5. Claim-Evidence 衔接

Artifact Inventory 完成后，才为候选 Bullet 建 Claim：

```text
Resume Point → Artifact → Candidate → Claim → 简历措辞 → 面试验证
```

Claim 必须引用 Candidate 的完整 Artifact ID、Resume Point 和源码证据集合，并保持 `candidate_wording` 与已选 Resume Bullet 完全一致。Artifact 描述“工程产物是什么”，Candidate 描述“如何教学展开与简历提纯”，Claim 描述“候选人准备承担什么具体主张”。三者不可互相替代。最终运行 `scripts/audit_source_fidelity.py` 输出覆盖率和逐条保真结果。

## 6. Bullet 写作与验收

黑体摘要优先直接暴露招聘者可识别的单一技术或 Artifact，例如：

- `MCP 工具接入`
- `命令行能力入口`
- `工具调用路由`
- `上下文装配`
- `会话记忆`
- `可恢复执行引擎`
- `运行轨迹基准集`

MCP Server、Adapter 和外部工具契约的实现归 `External Knowledge`；工具如何选择、披露、调用、拦截和回传归 `Harness`。同一 Artifact 只选一个主层，避免重复计分。

正文必须在自然语言中交代问题、实现、Artifact 与效果，但由 `dominant_signal` 决定信息顺序。具体策略、双版本写法与示例见 `references/star-bullet-writing.md`。

每条进入核心简历前必须回答：

1. 属于 Agent Architecture 哪一层？
2. 属于三条候选分轨中的哪一条？
3. 黑体能否看出一个主要核心技术，且不依赖斜杠拼词？
4. 具体 Artifact 是什么？
5. 是否只是普通后端能力？
6. 面试时能展示什么？
7. 状态、Ownership 和边界是什么？

任一关键答案为空，转入待确认或审计区。

### 6.1 STAR 验收

每条候选必须在 `star_semantics` 中分别记录 S、T、A、R，作为语义完整性检查；`teaching_bullet` 和 `resume_bullet` 都是一段连续自然语言，但可以按主卖点重排。简历区不得打印 `S/T/A/R` 标签。项目成稿中问题开头最多 2 条，至少包含 1 条 Artifact 驱动和 1 条技术决策或故障驱动，Eval 优先验证动作，相邻 Bullet 不得复用相同连接词链。

## 7. Evidence Navigation

编号不能脱离路径单独出现。完整输出包必须增加 `Evidence Navigation`，将 `R/H/RT/S/W/Q`、`Axx`、`artifact-*`、`claim-*` 映射到：当前输出章节、Skill-relative 参考文件、Workspace-relative 路径、Project-relative 源码路径，以及具体表格行/章节。

用户只给出不完整编号（例如“401”“101”“那个 01”）时，先检索当前输出包和 references；存在多个候选就列出候选，不得猜测前缀。

## 8. 输出包

一次完整 Resume/Scenario 生成目标包含：

1. 三板斧候选菜单：按分轨展示 12–18 条 `teaching_bullet`，并标明自动选择或用户选择结果；
2. 干净的可贴简历区：项目名、一句话简介、4–6 条从已选候选生成的 `resume_bullet`；
3. Agent Architecture Mapping；
4. Artifact Inventory；
5. Coverage Check；
6. Evidence Navigation；
7. Claim / Evidence / Ownership 审计；
8. 场景扩展与项目原生能力边界；
9. 待用户确认的问题与可降级措辞。

可贴简历区不得出现 R/H/RT/S、L0–L4、掌握度标签、route_id、Claim ID、Artifact 状态或审计术语。

# User Artifact Contracts

用户产物写入用户指定目录，不回写 Skill。

## Agent Project Model

每个项目一份，根字段为：

- `schema_version`, `project_id`, `target_role`, `scenario`；
- `artifacts[]`；
- `coverage`；
- `source_review`（进入候选菜单前必需，记录完整 Resume Point 审阅、映射和显式排除）；
- `candidate_menu`（进入简历生成时必需，项目导学等模式可省略）。

Artifact 保持以下英文枚举：

- `agent_layer`: `External Knowledge | Harness | Runtime | Memory | Eval | Workflow`
- `artifact_status`: `Implemented | Prototype | Scenario Extension | Design-only`
- `ownership`: `owner | participated | collaborated | unknown`
- `agent_relevance`: `agent_core | agent_supporting | ordinary_infra`
- Coverage: `covered | weak | absent | not_applicable`

Artifact ID 在项目内唯一；推荐 `artifact-<project-id>-NNN`。

### Candidate Menu

`candidate_menu` 包含外部 `project_name`、`project_intro` 与 `items[]`。每个候选必须包含：

- `id`, `track`, `artifact_refs`, `primary_artifact_ref`；
- `source_point_refs`, `source_evidence_refs`, `source_fidelity`；
- `summary_title`, `agent_capability`, `star_semantics`；
- `dominant_signal`, `teaching_bullet`, `resume_bullet`；
- `implementation_anchors`, `mechanism_chain`, `domain_artifact`, `distinctive_mechanism`；
- `scenario_overlay`, `selected`。

候选总数 12–18；三轨分别为 `access_knowledge | harness_runtime | eval_quality`。最终选择 4–6 条，项目名和摘要禁止斜杠，项目名不得使用源码品牌。场景候选必须同时引用 Base Artifact 与领域 Artifact。

`source_fidelity` 必须包含 `source_facts`, `resume_facts`, `tradeoff`, `failure_path`, `verification_path`, `result_or_boundary`。Teaching 保留全部来源事实和闭环字段，Resume 至少保留全部 `resume_facts`。Claim 的 `support_points` 与 `sources[].location` 必须覆盖已选 Candidate 的来源引用。

## Claim Ledger

一名候选人跨项目共享一份账本。每条 Claim 必须包含：

- `id`, `project_id`, `artifact_refs`, `support_points`；
- `claim_types`, `claim_basis`, `source_fact`, `candidate_wording`；
- `sources`, `attribution_scope`, `responsibility_level`, `result_type`；
- `verification_status`, `allowed_uses`, `interview_details`；
- `boundary`, `risk_notes`, `last_verified`。

枚举：

- `claim_basis`: `project_source | user_attested | contribution | scenario_design | jd_assumption`
- `claim_types`: `ownership | technical | architecture | metric | result`
- `attribution_scope`: `personal | team | project | scenario`
- `responsibility_level`: `participated | module_owner | delivery_lead | project_owner | not_applicable`
- `result_type`: `personal_actual | team_actual | phase_result | estimate | usage_reach | deliverable | none`
- `verification_status`: `confirmed | pending | stale | excluded`
- `allowed_uses`: `audit | resume_draft | resume_final | interview`

只有 `confirmed` Claim 可以进入 `resume_final`。`sources` 只保存定位证据所需信息，不复制密钥、客户数据、内部邮件或私人聊天全文。

## Resume Compilation

公开简历基础数据包含 `profile`、`education`、`experience`、`skills` 和可选 `project_settings`。`project_settings` 只保存项目角色、日期与公开链接，不能提供项目名、简介或 Bullet。

基础数据可从 `assets/templates/resume-data-template.json` 复制；该文件虽然沿用旧名称，但现在是编译输入模板，不是可绕过门控直接渲染的终稿。真实验收不得导入 `tests/` 下的 fixture 或 helper；测试夹具只能验证规则的确定性行为，不能代替适配器 Resume Point、固定源码快照、用户证据或内容验收。

`compile_resume_data.py` 按模型顺序生成 `projects[]`：项目名和简介来自 `candidate_menu`，Bullet 只来自 `selected=true` 的 `resume_bullet`。每条 Bullet 必须恰好匹配一个同项目、同措辞、同 Artifact 引用的 `confirmed + resume_final` Claim。公开 JSON 不含项目内部 ID；对应关系写入独立 `resume-generation-audit.json`。

## Interview Session

v2 会话记录面试契约、问题预算、当前 Claim、必需证据、源码锚点、Ownership、攻击历史和实现证据。会话状态限定为 `verified | partial | unverified | contradictory | not_covered`；成熟度限定为 `unverified | partial | source_verified | implementation_verified`。Grill 一次只提出一个问题；连续两次没有新增证据时停止该分支。场景 Claim 不得以 `source_verified` 代替真实实现闭环。

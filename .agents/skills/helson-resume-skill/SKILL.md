---
name: helson-resume-skill
description: 中文 AI Agent 技术岗位求职闭环技能：从开源贡献、项目证据复盘和源码导学，到 Agent 项目建模、简历生成、可编辑 HTML/PDF 制作与逐题模拟面试。适用于有项目仓库、AI 编程记录、目标 JD 或现有简历的真实性优先求职任务；不用于非技术岗位或虚构经历。
---

# Helson Resume Skill

把项目事实、个人参与、证据、简历表述和面试回答维护为同一条可追溯链路。只服务中文 AI Agent 技术岗位；项目源码能证明项目能力，不能自动证明用户参与。

## Mode Routing

用户可以显式写 `mode: <name>`，也可以用自然语言触发。一次请求涉及多个模式时，按依赖顺序执行；不要让用户重复提供当前对话已有材料。

| Mode | 触发与结果 | 必读 |
| --- | --- | --- |
| `contributor` | 找真实开源问题、准备最小 diff、验证并在逐项确认后提交/跟踪 PR | `references/modes/contributor.md` |
| `evidence-recap` | 把对话、PR 或交付记录还原为九段证据链 | `references/modes/evidence-recap.md` |
| `project-guide` | 生成源码学习路径、调用链、设计取舍、面经与证据索引 | `references/modes/project-guide.md` |
| `resume` | 建模 Artifact、门控 Claim、对齐 JD 并生成可贴简历 | `references/modes/resume.md` |
| `render` | 将已确认内容写入可编辑 HTML，并按需导出 PDF | `references/modes/render.md` |
| `interview` | 通用对抗式 Predict / Grill / Review / Retry，以源码、Ownership 和实现证据闭环 | `references/modes/interview.md` |
| `project-onboard` | 为新项目创建可发现的独立适配器 | `references/modes/project-onboard.md` |
| `full-flow` | Evidence → Model → Resume → Render → Interview | `references/modes/full-flow.md` |

“修改项目表述”默认走 `resume`；“制作文件、套模板、导出 PDF”走 `render`；“项目怎么学/源码怎么走”走 `project-guide`；“问穿简历”走 `interview`。`full-flow` 不自动进入 `contributor`，也不产生任何外部写操作。

## Project Adapter Resolution

在需要项目事实的模式中：

1. 扫描 `projects/*/project.json`，按 `project_id`、`display_name` 或 `aliases` 匹配，不维护硬编码项目列表。
2. 匹配后只读取该适配器声明的资料；先校验 manifest 与源码哈希，再使用源码索引。
3. 用户同时选择多个项目时，为每个项目建立独立 Agent Project Model；Claim 必须携带 `project_id`，不得跨项目引用 Artifact 或编号。
4. 找不到项目时可以先基于用户材料输出待核验草稿；需要持久接入时进入 `project-onboard`，不要把新项目规则写进本文件。

适配器接口见 `references/adapter-contract.md`。用户产物接口与英文机器枚举见 `references/data-contracts.md`。

## Shared Generation Core

`resume`、`project-guide`、`interview` 和 `full-flow` 共用以下事实链：

```text
源码 / 用户材料 / PR / 旧简历
→ 项目事实、个人动作、结果证据、未知项分离
→ 完整 Resume Point 审阅与源码证据定位
→ External Knowledge / Harness / Runtime / Memory / Eval / Workflow 映射
→ Artifact 状态、Ownership、Evidence、Scope Boundary
→ Coverage Check 与岗位相关性排序
→ 12–18 条三轨 Candidate Menu 与 4–6 条选择结果
→ Resume Point → Artifact → Candidate → Claim 来源保真门禁
→ 编译公开简历数据 → ASu HTML/PDF、面试和文件交付
```

所有项目生成先读 `references/agent-project-modeling.md` 与 `references/claim-evidence-ledger.md`。场景化任务再读 `references/scenario-router.md`，确定 route 后才读取适配器的场景规则和通用行业库对应章节。不得把行业名替换当成场景实现；没有新增可指认 Artifact 时，标记为场景换皮并停止生成强主张。

进入 `resume` 时还必须读取 `references/star-bullet-writing.md` 与适配器声明的 `candidate_menu_guidance`。先完整审阅适配器 Resume Point 并建立 Artifact Inventory，再生成候选菜单。Teaching Bullet 保留机制、取舍、失败路径与验证链；Resume Bullet 可提纯但必须保留关键状态、协议、门禁与结果。最终文件只能消费 `scripts/compile_resume_data.py` 的编译结果，禁止手工把 Resume Point 库或候选草稿直接写入模板，真实验收禁止从 `tests/` 夹具生成内容。

## Truthfulness Gate

- `Implemented` 才能写实现/构建；上线、生产和业务收益仍需独立证据。
- `Prototype` 使用“搭建原型、验证、打通局部链路”。
- `Scenario Extension` 使用“设计并扩展、定义契约”；只有验证证据存在时才写“验证”。
- `Design-only` 只写设计、规划或提出方案。
- Ownership 未确认、Claim 非 `confirmed`、证据过期或被排除时，不得进入最终简历或 PDF。
- 不编造公司、职位、时间、技术栈、指标、用户量、生产事故、开源状态或个人 Owner 归因。
- 最终对外内容不得出现 Claim ID、Artifact 状态、R/H/RT/S 编号、掌握度、route_id 或审计标签。

## Output Location

Skill 内文件是只读规则、模板和项目资料。用户账本、模型、HTML、PDF、截图、课程和面试复盘必须写入用户指定目录；未指定时先询问，或仅在对话中给出草稿。不得把真实个人信息写入 Skill、示例或第三方母版。

## Validation

创建或更新机器可读产物时，按需运行：

```bash
python3 scripts/validate_project_adapter.py projects/<project-id>
python3 scripts/validate_agent_project_model.py <agent-project-model.json>
python3 scripts/validate_claim_ledger.py <claim-ledger.json>
python3 scripts/validate_resume_package.py <model.json> <ledger.json> [--resume <paste-ready.md>]
python3 scripts/audit_source_fidelity.py --model <model.json> --ledger <claim-ledger.json> --resume <resume-data.json> --output <audit.json>
python3 scripts/compile_resume_data.py --base <resume-profile.json> --model <model.json> --ledger <claim-ledger.json> --output <resume-data.json> --audit <audit.json>
python3 scripts/validate_interview_session.py <interview-session.json>
```

校验器只能证明结构和确定性边界，不能证明真实世界经历。

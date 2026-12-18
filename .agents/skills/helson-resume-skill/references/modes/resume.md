# Resume Mode

生成前读取通用 `agent-project-modeling.md`、`claim-evidence-ledger.md`、`star-bullet-writing.md`，再读取当前适配器声明的项目资料。

## Base Flow

1. 分离项目事实、用户参与、结果证据和未知项；真实验收禁止使用 `tests/` 夹具生成内容。
2. 读取适配器完整 Resume Point 表与固定源码快照；逐条建立 Artifact Inventory 并记录 `source_review`，达到 100% 审阅和映射后再筛选候选。可先运行 `scripts/init_source_fidelity_model.py <project-id> <output>`。
3. 完善 Agent Project Model，标记 Agent Layer、Artifact 状态、Ownership、证据、可展示入口、Scope Boundary 和 Agent 相关性。
4. 运行 Coverage Check；缺失层写 `absent` 或 `not_applicable`，不得补造。
5. 结合适配器的 `candidate_menu_guidance` 生成 12–18 条三轨候选菜单：能力与知识接入 4–6 条、Harness/Runtime 5–8 条、Eval/质量保障 3–4 条。不得直接从 Resume Point 库机械抽取并换词。
6. 每条候选同时生成教学版和简历版，具备完整 STAR 语义、来源点、两个真实源码/测试定位、至少两个实现锚点、三步机制链、取舍、失败路径、验证链和一个主导信号。Teaching 保留完整机制；Resume 可提纯但不得丢失关键状态、协议、门禁和结果。
7. 根据目标 JD、用户掌握度和跨项目差异选择 4–6 条：至少 1 条接入、2–3 条 Harness/Runtime、1 条 Eval，并同时覆盖 Artifact 与架构决策/失败处理主卖点。
8. 每条已选简历版 Bullet 建一个主 Claim；只有措辞、Artifact、Resume Point 与源码证据完全一致的 `confirmed + resume_final` Claim 才能进入编译结果。
9. 使用 `scripts/compile_resume_data.py` 从模型和账本生成公开 `resume-data.json` 与独立审计报告，不手工复制项目 Bullet；随后运行 `scripts/audit_source_fidelity.py` 生成来源覆盖率与信息保真报告。

## Scenario Flow

先从 JD 提取业务问题、数据源、决策动作、风险和关键词；使用 `scenario-router.md` 选择单一 route，再读取适配器的场景规则与通用行业库对应段落。场景新增 Adapter、CLI/MCP、Schema、Knowledge、Skill/SOP、Memory、Trace、Dataset、Eval、Regression Gate 或 Reviewer 都必须单独标状态和 Ownership。

## Final Output

可贴区只包含重新命名后的项目名、一句话项目简介和 4–6 条互不重复的自然语言 Bullet。黑体摘要直接露出 MCP/CLI、Tool Calling、Context Engineering、Agent Runtime、Memory、Agent Eval 等可识别概念；正文交代具体问题、工程动作、Artifact 和可验证结果。项目名、摘要和正文不得出现 MiniClaw、Craft Agents 等源码品牌。

审计区保留 Architecture Mapping、Artifact Inventory、Coverage、Evidence Navigation、Claim/Evidence/Ownership、场景边界、待确认项、降级措辞和面试入口。可贴区不得泄漏审计字段。

推荐编译命令：

```bash
python3 scripts/compile_resume_data.py \
  --base <resume-profile.json> \
  --model <project-a-model.json> \
  --model <project-b-model.json> \
  --ledger <claim-ledger.json> \
  --output <resume-data.json> \
  --audit <resume-generation-audit.json>

python3 scripts/audit_source_fidelity.py \
  --model <project-a-model.json> \
  --model <project-b-model.json> \
  --ledger <claim-ledger.json> \
  --resume <resume-data.json> \
  --output <source-fidelity-audit.json>
```

# Interview Mode

围绕简历与 JD 的真实 Claim 执行 `Predict | Grill | Review | Retry`。只有一个通用 Interviewer；项目适配器只提供项目事实、源码锚点、技术边界和场景契约，不包含独立面试引擎。需要模拟时读取通用面试契约、问题评分契约和复练规则。

## Adversarial Interview Loop

```text
读取 Project Model / Claim Ledger / 源码锚点 / 场景契约
→ 选择风险最高且未闭合的 Claim
→ 在提问前锁定 required_evidence
→ 只问一题
→ 从回答中抽取事实、源码锚点、Ownership 和可执行证据
→ 与源码、前文和简历原句交叉检查
→ 选择下一个攻击模式或关闭分支
```

对话中先由 Agent 输出结构化 assessment，再由 `scripts/interview_engine.py` 计算状态和下一攻击方向。不接受模型直接声明“已验证”。

## Predict

提取 Ownership、Metric、Technical、Architecture 和 Result Claim，建立 JD 能力矩阵，按相关度、追问概率、表述风险和证据缺口排序。问题必须标明来源、考察意图、必要证据和下一层追问；不默认生成长篇标准答案。

## Grill

建立面试契约，为当前问题锁定 required evidence；每轮只问一个问题，等待回答后再追问、降阶、切换或结束。用户回答前不展示完整问题树。连续两次没有新增证据时停止该 Claim。

自适应攻击规则：

- 只讲概念：追问输入、数据流、状态转移和代码入口。
- 像背答案：改问反事实，改变一个关键前提。
- 实现笼统：要求项目相对路径、符号、关键分支和测试。
- 没有失败路径：注入超时、重复、崩溃、迟到或脏数据。
- Ownership 过度：要求 Commit、Diff、设计记录或可核验的个人动作。
- 场景换皮：要求 Domain Schema、Fixture、Connector/Tool、Workflow 和专有 Failure Mode。
- 声称已实现：要求可运行代码、Trace、Eval Dataset、Reviewer/Approval 和 Tests。
- 连续两轮无新证据：关闭分支并降级，不用同义句继续绕问。

## Implementation Closure

场景 Claim 的竖切实现链是：

`Domain Schema → Fixture → Connector/Tool → Workflow/State Machine → Trace → Eval Dataset → Reviewer/Approval → Tests`

只有八类证据均有可定位产物，源码锚点可读，Ownership 已确认，required evidence 全部满足，且 Artifact 已是 `Implemented` 时，才能进入 `implementation_verified`。八类产物必须写成 artifact root 下真实存在的安全相对路径；只写文件名、口头声称或越界路径不算证据。`Prototype` 即使链路完整，也只能保留原型口径。否则保持 `partial`，简历只允许设计/原型口径。

基座项目 Claim 可进入 `source_verified`，但不等于场景已实现。

## Review

依据会话账本区分 `verified / partial / unverified / contradictory / not_covered`，列出触发判断的回答证据、需要补事实/知识或降低强度的内容。样本不足时不为整份简历给精确总分。

## Retry

只选择 partial、unverified 或 contradictory Claim；使用变体、反事实、故障、证据或 60 秒压缩题，不机械重复原题。只有出现新增证据时才能升级状态。

## Deterministic Commands

```bash
python3 scripts/build_interview_session.py --ledger <claim-ledger.json> --model <model.json> [--model <model.json>] --session-id <id> --output <interview-session.json>
python3 scripts/interview_engine.py next <interview-session.json>
python3 scripts/interview_engine.py record <interview-session.json> <assessment.json> --artifact-root <artifact-dir> --output <updated-session.json>
python3 scripts/validate_interview_session.py <updated-session.json> --artifact-root <artifact-dir>
```

`next` 只输出一个问题契约。`record` 接收 Agent 从用户回答中抽取的结构化证据，但状态迁移由脚本门控。

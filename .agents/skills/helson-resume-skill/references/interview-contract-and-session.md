# 面试契约与 Session Ledger

本文件用于 Resume Skill 的 Q&A Prediction、Grill、Review 和 Retry 模式。默认只在当前会话维护状态；用户明确要求保存时才导出 JSON。

## 面试契约

缺少信息时使用默认值，不重复盘问：

    role: 从 JD 或用户画像推断
    round: 技术面
    duration_minutes: 30
    feedback_policy: deferred
    hint_policy: on_request
    max_followups_per_claim: 5
    language: zh-CN

用户明确指定的轮次、时长、反馈方式或题型优先。

## Session Ledger v2

新会话使用 `assets/templates/interview-session-template.json`。每个 Claim 除了基本状态，必须记录：

- `project_id / bullet_id / agent_layer / scenario_route / artifact_status`；
- `source_anchors / evidence_level / ownership_scope / required_evidence`；
- `implementation_proof`：八类竖切实现证据；
- `asked_question_ids / attack_history`：用于防止 Retry 重复原题；
- `no_new_evidence_turns / branch_closed / closure_reason`：用于确定性收口；
- `mastery_state`：`unverified | partial | source_verified | implementation_verified`。

v1 账本只保留读兼容；恢复模拟时应迁移到 v2，不得使用 v1 的缺失字段做高置信判定。

会话状态：

- verified：必要证据得到支持；
- partial：部分支持，仍有明确缺口；
- unverified：无法提供最低限度事实；
- contradictory：与简历或前文存在未解决冲突；
- not_covered：本轮未覆盖。

账本只记录用户回答中的证据、缺口和冲突，不记录模型臆测，也不记录整段聊天记录。源码锚点只接受 Project-relative path 加符号/测试定位；源码包不可读或哈希不匹配时，必须把该题标为 source_unverified。

`verified` 只是会话结果，必须由成熟度门控支撑：基座 Claim 需为 `source_verified`；场景 Claim 需为 `implementation_verified`。不允许把源码项目存在的能力当成用户个人实现证据。

## 恢复规则

- 当前会话有账本时，从未结束 Claim 或最高优先级缺口继续。
- 没有可恢复记录时，明确说明并要求用户提供上次复盘或重新开始。
- 不假装记得丢失的问题、回答或状态。

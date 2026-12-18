# 实现状态与易夸大的边界

更新时间 2026-10-04，固定 main 679e09e8。代码状态随版本变化；以下是本包基线，不是永久限制。

## 分维度记录，不用一个“已完成”覆盖全部

- implementation：代码/迁移是否存在
- wiring：入口、调用者、执行者、状态消费者是否接通
- tests：测试仅存在，还是哪天在哪个提交/环境实际运行通过
- demo：静态 fixture、脱敏录制、受控 provider 或实时应用
- integration：真实第三方账户/企业租户是否完成收发和回读
- business_acceptance：指定业务目标是否独立验收
- ownership：用户实际做了哪些决策、实现、验证

按能力分列的当前记录见 [状态账本](../assets/implementation-state-ledger.json)。一个维度为真不能补齐另一个。项目级可写“实现接口和校验机制”；个人履历还需归因。

## WhatsApp 与飞书

WhatsApp：CRM Inbox、provider adapter、消息发送 handler 和辅助回复消费器存在；queued、sent、receipt、客户回复不可合并。有本机受控 provider/receiver 验证，不等于真实 WhatsApp 客户收发。本包没有执行真实发送。

飞书：存在一次性成员绑定、外部 tenant/member/thread 映射、raw-body 签名和时间窗检查、加密 inbox/outbox、持久 job、租约和有限续跑。签名具体是 SHA-256(timestamp+nonce+encryptKey+rawBody)，不要套写成 HMAC。事件作为事实输入，不能从一条“可以”推断报价批准。真实企业应用未接入验收；没有依据写“飞书卡片批准”“完整 OA”或“全渠道客服”。

## 当前关键缺口

- 普通 Workbench start/resume 把候选设为空数组。已有 send 提案落库/决策/发送消费者，不能证明普通文本输出能生成提案。辅助 CRM 回复链路独立，不可相互借用证明
- UI 每次消息生成独立 Run。可见的聊天历史不等于模型获得连续上下文
- Specialist 有独立子运行和只读角色；严格跨子运行、resume、单 provider 请求的预算硬约束仍不能宣称。已修复累计用量重复相加，回合后检查仍可能有超额窗口
- 队列结算按领取身份条件更新；Workbench 关键副作用做租约前置检查，但部分检查与写入不是同一事务，不能说所有 Run 更新都具备原子 fence。恢复不能撤销已经发出的远端请求；取消不是 exactly-once
- 联系人字段清空、部分 tags、跟进导航、Inbox 新草稿回调等仍有待单独验证的交互；不可因为 UI 页面存在就写全部 CRUD 全部通过
- 商业条款组件要求来源/回执/版本对应；不证明法律身份、任何自由文本条件都接受或整个 Mission 完成

正式简历选这些边界内已经站得住的贡献，面试时诚实说明局限；无须在每条正文后附缺陷列表。

## Memory / RAG / Eval

组织记忆是发布政策；客户 checkpoint 是服务上下文状态；客户确认事实以 SQL 为权威；Mem0 是可选排序/投影；WeKnora 是公司知识检索。不能把客户偏好变成公司政策，也不能让公司 Wiki 代替报价审批。

RAG 引用使用实际 chunk 的索引版本与 hash；引用存在并不证明所有自然语言断言正确。WeKnora retrieve-only 已有适配，生成硬预算和完整派生发布审批未验收。Langfuse 是可选投影，CRM SQL 是运行事实来源；导出 drain 不是目标落库回读。

## 历史运行报告应怎样使用

来源 E50（2026-10-03 报告，所述本机合成环境）：记忆查询 completed，semantic Judge 92、总评 89/needs_review；多 Agent 有最终报告，但总评 79/needs_review、semantic Judge 80。不要混淆 final report 存在、Run 终态和质量判定，也不要将 Judge 分数写成准确率。

报告中的单测/数据库/浏览器通过数属于特定代码树和环境。main 合并说明记录了未重跑的 DB/浏览器与环境例外，不能复制历史全量数字宣称本次全部通过。静态演示和录制不调用真实模型。PR #3 的 motion 修改未合并到本基线，不能加进 main 成果。

## 默认禁止的推断

没有数字证明：提效百分比、成本降低、吞吐、成功率、转化率、商家/用户规模。
没有客户证据：上线、生产稳定、真实跨境客户规模、商业闭环。
没有归因：独立/主导/负责全部平台、从零自研所有模块。
没有接通证据：全渠道、自动 CRM 执行全闭环、万能多 Agent、自动知识生成发布、自动记忆抽取。

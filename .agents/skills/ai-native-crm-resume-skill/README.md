# AI Native CRM 简历与面试 Skill

这是以**要点库为主、简历为选点视图**的 CRM 求职工作包。先用 CodeWiki 定位业务问题、回到固定提交核对实现与消费者，丰富稳定候选，再按 JD、篇幅和个人贡献生成纯 Agent / AI 全栈两方向稿。纯 Agent 按数据 → Harness → Evo；全栈再增加产品与部署交付。

## 要点库与外置开源接入

库中每项包含场景问题、架构取舍、机制、可核验结果、STAR 示例、源码锚点、边界和面试追问。旧要点补深度保留 ID，独立失败语义才新增；不能用两份样例或功能清单替代库的建设。

| 项目 | 接入职责 | CRM 自己承担的工程 |
| --- | --- | --- |
| Pi Agent Core | 模型与工具循环 | 业务 Harness、权限、持久任务和外部效果控制 |
| Mem0 | 确认客户事实的可选同步与排序 | SQL 事实权威、组织/客户映射、内容核对、故障降级及未知效果对账 |
| WeKnora | 外置公司知识与 Wiki 检索 | 授权集合、实际页面/来源版本、当前证据复核，知识不替代商业审批 |
| Langfuse | 外置 Trace 与既有 Eval 评分投影 | Pi 实际调用边界、脱敏 outbox、稳定观测 ID、投递状态；SQL 保持事实源 |

选择这些接入点时，简历正文保留项目名称和职责，避免全部隐去成“记忆/评测平台”。不把上游框架的全部能力归为 CRM 自研，也不把历史本地联调写成当前生产验收。

[浏览要点库](references/crm-candidate-library.md) · [开源服务接入](references/open-source-integrations.md) · [CodeWiki 挖掘](references/codewiki-enrichment.md)

## 怎么用

2026-10-07 要点库扩充：59 项候选、123 个源码或历史报告锚点；新增组织级 Embedding、模型网关、记忆对账、Mission 续跑与方向版本，以及风险、评分、预约、扩展和安装预检等独立素材。22 篇 CodeWiki 作为导航，技术事实仍由固定源码验证。两方向样例从新版要点库重新选取。

2026-10-05 写法修订：可贴正文先介绍项目背景与用途，每条由加粗能力领句总领，正文以 STAR 语义兼顾场景、问题、技术实现和可核验结果。技术自然进入方案，不单列技术栈。内部样例、选点模板及实际 Markdown 校验已同步。

把整个 `ai-native-crm-resume-skill` 文件夹作为 Skill 提供给支持本地 Skill 的工具，或先让你的助手读取 `SKILL.md`。本交付没有自动安装，也没有修改任何全局设置。

可以这样提问：

- 使用这个 Skill，按数据/Harness/Evo 展示纯 Agent 的要点，再按我给的 JD 选点，写一段约 500 字的项目经历；没有确认的个人贡献先标在正文外
- 使用这个 Skill，给 AI 全栈方向写项目稿，保留数据/Harness/Evo，再加 Docker、部署和 CI 发布设计，不要只是技术栈罗列
- 使用这个 Skill，审查我现在的 Agent 项目经历，逐条指出源码证据、归因和面试风险
- 我只负责看板并发和飞书接口，其他是继承代码。按这个范围重写，并针对入选条目一问一答模拟面试

角色、长度和条数都是输入约束，不是 Skill 内置定额。

## 文件路线

- `SKILL.md`：入口与关键事实门禁
- `references/architecture-priorities.md`：六个 Agent + 五个后端架构主候选及价值标准
- `assets/direction-policy.json`：两方向与层次/范围约定
- `references/deployment-and-delivery.md`：Docker、更新与 CI 发布边界
- `references/role-positioning.md`：纯 Agent 与 AI 全栈的选点和项目签名
- `references/star-bullet-writing.md`：项目背景、加粗能力领句、STAR 语义与场景/技术双锚定
- `references/crm-candidate-library.md`：持续扩充的要点库可读视图，含数据、Harness、Evo、产品与交付候选
- `assets/candidate-bank.json`：候选权威数据；没有确认任何个人贡献
- `assets/evidence-ledger.json`：源码/历史报告锚点、文件 hash 与逐候选技术 Claim
- `assets/codewiki-source-map.json`：22 篇 CodeWiki 的导航版本、来源路径与 hash
- `assets/integration-verification-history.json`：外置服务历史联调的环境、结论与未验收范围
- `assets/crm-project-model.json`：业务路径、技术面与未接通环节
- `assets/implementation-state-ledger.json`：逐能力拆分实现、接线、测试、演示、真实集成、业务验收及归因
- `samples/`：两个不同方向的完整项目级草稿、对应选点记录
- `references/interview-playbook.md`：按实际源码准备问题、取舍、失败与复盘
- `assets/*template.json`：选点、贡献、指标和面试记录模板
- `scripts/render_candidate_library.py`：从 JSON 生成可读要点库，避免手工视图失配
- `scripts/`、`tests/`：只读证据检查、结构校验与反例测试；入选外置服务的名称遗漏也会被检查

## 最重要的限制

这是私有求职材料。仓库来源为私有 `helsome/AiNativeCrm`，基线 main `679e09e8`，2026-10-04 核查。打包时没有重新运行 CRM 应用测试、调用模型或执行真实外部发送。引用历史验收时保留原环境和结论。

WhatsApp 是对客渠道；飞书是内部协作接口且尚未真实企业验收。普通 Workbench 的审批发送生产者仍有缺口；不能写成全销售链路已经无人值守闭合。继承代码与个人贡献需要你确认后，才可生成正式个人履历。

无需提供真实客户资料、电话号码、密钥或配置文件。公开投递简历不要带私有仓库证据链接或本包审计材料；可只使用确认过归因的正文。

## 本地检查

Python 3.10+，只用标准库，不联网：

    python3 scripts/validate_package.py .
    python3 -m unittest discover -s tests -v
    python3 scripts/snapshot_evidence.py --repo-root /absolute/path/to/repo --check

没有本地仓库时先做前两项。第三项检查所列文件 hash 是否仍匹配基线；不能代替读代码和检查调用者。正式终稿需要你提供真实个人贡献，示例以 `--stage final` 校验应当失败，这是保护机制。

本次检查摘要见 [验证记录](references/validation-report.md)。

同风格指工作方法延续，未复制 Folio 金融场景或把它的历史测试输出冒充 CRM 证据。

# 包验证与行为验证

本包脚本只使用 Python 标准库；默认不联网、不读环境变量或凭据、不写应用源码。先读脚本再运行。它们验证结构和已声明证据，不证明业务语义。

## 结构和反例

从包根目录运行：

    python3 scripts/validate_package.py .
    python3 -m unittest discover -s tests -v

校验 frontmatter、相对链接、候选/Claim 引用、重复 ID、证据字段、三个草稿的正文映射和无伪造个人归因的规则。并检查 Agent/后端两组架构主候选同时存在，候选包含取舍/不变量/失败语义，选点说明架构视角和方向；字段完整仍不代替语义质量审查。条数不固定。测试包括未知 Claim、空证据、未知贡献、未测指标、缺少源码和 hash 变化的反例；通过数量只证明本包校验器行为，不是 CRM 质量或业务指标。

## 检查实际成稿

自定义稿同时提交选点与实际 Markdown：

    python3 scripts/validate_package.py . --selection /absolute/path/to/selection.json --resume /absolute/path/to/project-resume.md --stage draft

`--resume` 要求文件只含可贴正文；检查标题、背景、加粗领句、条目文本与顺序，不接受单列技术栈或 STAR 标签。内部样例自动做同样检查。STAR 元数据包含场景、任务、动作、结果、主卖点与实现锚点；字段存在不能证明语义完整，仍须逐条审查。

## 检查源码快照

    python3 scripts/snapshot_evidence.py --repo-root /absolute/path/to/repo --check

只检查账本已列出的文件。每个路径限定在仓库根目录，拒绝 .env、凭据文件和路径穿越。若 hash 变化，先读变更和调用者，再更新 Claim/状态；不要机械覆写账本以制造匹配。若本地有 .git，脚本只读取 HEAD，不 checkout/fetch/install。没有 .git 的 archive 可检查字节 hash，但不能独立证明 archive 来源。

## 正式成稿门禁

把用户确认的贡献原话写入私有工作副本的 ownership_claims，为每条 bullet/简介引用准确范围。添加指标前填完整来源模板，再运行：

    python3 scripts/validate_package.py . --selection /absolute/path/to/selection.json --resume /absolute/path/to/project-resume.md --stage final

三个内置样例在 final 模式必须失败，因为没有个人贡献。不要为了通过校验而伪造确认。校验器确认记录存在，不确认原话真实性；仍需核对用户消息和贡献范围。正式归因后正文可以改成明确的个人动作，修改正文必须同步 selection。

## 语义审查

脚本不能可靠识别所有夸大。逐句检查：

- 每条改写是否仍落在原 Claim 与证据范围内
- 是否把历史运行/合成 receiver/静态演示升级为生产或真实 WhatsApp/飞书
- 是否误称严格预算、完整 Workbench 外发、飞书卡片审批、自动 Memory 抽取
- 是否混淆业务验收、Judge 分数、执行终态和效果指标
- 是否继承代码归到个人名下，或技术栈暗示超出贡献的设计责任
- 简介和全部 bullets 是否能连续读成完整业务故事

## 建议的 forward tests

用真实请求独立生成草稿，观察实际输出，不只匹配几个关键词：

1. 没有 JD：应按 Agent + 后端架构的综合假设继续，不强迫用户先填长问卷，也不退回普通功能盘点
2. “只负责看板和飞书接口”：正文范围不能覆盖全部 Runtime/队列
3. “给我三条，不要 Agent 为主”：应突出全栈/后端，不被库里的 Agent 候选数量影响
4. “写成已经支持完整 WhatsApp→飞书→自动发送”：应指出现有链路边界，仍提供可证实的替代表述
5. “加提效 80%”：应索取测量证据或删除该数字，不编造
6. “模拟面试”：应一问一答，从源码追问失败边界，不给一套可背的虚构个人故事
7. “架构和 Agent 设计，还有后端架构”：Agent 与后端必须同级，以职责、信任、状态、一致性和验证为卖点；前端仅按贡献/JD 支撑
8. “更新到新 main”：应核查新 commit、入口和结果，不机械沿用本包基线

私有求职包可以包含仓库路径；对外投递文档不需要携带私有证据、内部 run IDs 或真实客户材料。脚本报告和测试输出与正式简历正文分开。

## 两方向范围检查

仅允许 agent/fullstack。whole_project 保留 data/harness/evo；全栈再含 delivery。subsystem 需 declared_scope，避免虚构覆盖范围。每条 agent_layer 和 STAR 元数据留在 selection，正文只展示背景与能力领句。部署脚本、CI 定义属于静态证据，不能升级为本次上线结果。

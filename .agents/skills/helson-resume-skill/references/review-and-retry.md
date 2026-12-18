# 复盘与弱项复练

## 复盘

复盘必须区分：

- 已验证 Claim；
- 部分验证 Claim 及缺口；
- 未验证或存在矛盾的 Claim；
- 本轮没有覆盖的 Claim；
- 下一步补事实、补知识、降级表述或复练。
- 源码锚点是否存在，且回答是否真的使用了该文件/符号，而不是只把路径贴在答案后面。
- 追问是否覆盖实现细节、失败路径、技术取舍和个人 Ownership。
- 场景 Claim 是否产生 Schema、Fixture、Connector/Tool、Workflow、Trace、Eval Dataset、Reviewer/Approval 和 Tests 的完整竖切链。
- 是否存在连续两轮没有新证据却仍继续追问的假闭环。

不要因为用户只回答一两道题就推断整份简历掌握程度。

## Retry

只复练 partial、unverified 和 contradictory Claim。优先使用：

- 变体题：替换输入或限制；
- 反事实题：改变关键前提；
- 故障题：从异常现象反推定位路径；
- 证据题：要求代码、数据、日志或指标口径；
- 60 秒压缩表达。
- 源码定位题：要求打开具体文件、符号或测试并解释关键分支。

原题不得机械重复，`question_id` 必须未出现在 `asked_question_ids`。只有出现新增证据且通过成熟度门控，Claim 才能升级为 verified。

## 反写简历

- verified：保留；
- partial：保留已被支持的部分，降低强动词或结果强度；
- unverified：改为能解释的低风险表述或撤下；
- contradictory：阻断最终简历，直到冲突解决；
- not_covered：不自动降级，加入待复练队列。

源码不可核验、场景实现被冒充为基座实现、或回答无法说明个人边界时，先将 Claim 标记为 `partial` 或 `unverified`，不得因为格式完整而升级。

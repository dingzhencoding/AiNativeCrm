# Project Onboard Mode

把新的 AI Agent 项目接入为独立适配器，不修改通用核心。

1. 确认 `project_id`、显示名、别名、源码目录或 ZIP、快照日期和可用 Commit。
2. 运行 `python3 scripts/init_project_adapter.py <project-id> --display-name <name>` 创建骨架。
3. 复制或归档源码到适配器 `references/`，生成 SHA-256、根目录、入口和源码索引。
4. 编写项目简介与技术边界；将项目事实映射为 Resume Points 和面试题，但不要复制通用场景、Claim 或面试规则。
5. 补齐 `project.json` 的引用、编号命名空间和 Agent Layer。
6. 运行 `validate_project_adapter.py`；再用一个 Base Resume 和一组源码追问做前向验证。

适配器缺少源码时允许 `source.archive=null`，但源码级主张必须标记未核验；不得伪造文件路径、符号或 Commit。

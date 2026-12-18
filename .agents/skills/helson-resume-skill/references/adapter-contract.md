# Project Adapter Contract

项目适配器把可变化的项目事实与通用求职流程隔离。新增项目只能增加 `projects/<project-id>/`，不得修改核心路由或在通用校验器中新增项目常量。

## Required layout

```text
projects/<project-id>/
├── project.json
├── project-profile.md
├── technical-boundaries.md
├── assets/
│   ├── source-manifest.json
│   └── agent-project-model-template.json
└── references/
    ├── resume-points.md
    ├── candidate-menu-guidance.md
    ├── interview-qa.md
    └── codewiki-index.md
```

适配器可按需加入源码 ZIP、Wiki、技术手册、组合方案、场景覆盖、Evidence Navigation 和专用校验器。

## `project.json`

必填字段：

- `schema_version`: 当前为 `1`。
- `project_id`: 与目录名一致，只能使用小写字母、数字和连字符。
- `display_name`, `aliases`: 用户请求匹配入口。
- `source`: `archive`、`root_directory`、`sha256`、`snapshot_date`、`source_commit`；没有 Commit 时为 `null`。
- `entrypoints`: 项目相对路径数组。
- `references`: 至少声明 `profile`、`technical_boundaries`、`resume_points`、`interview_qa`、`code_index`。
- `support_point_namespaces`: 每个编号前缀对应的正整数上限。
- `agent_layers`: 当前适配器可覆盖的 Agent 六层子集。

可选字段：

- `references.combo_plans`、`scenario_architecture`、`evidence_navigation`、`source_driven_qa`；
- `references.candidate_menu_guidance`：该项目可成立的候选方向、外部项目命名与跨项目差异化建议；通用配额、STAR、Claim 和渲染规则不得复制到这里；
- `scenario_overrides`: 场景 ID 到局部参考文件的映射；
- `validators`: 相对于适配器根目录的项目专用校验脚本。

所有声明路径必须留在适配器目录内。源码哈希不匹配时，旧索引只能作为历史材料，不能作为当前实现证据。

## Resolution

运行时扫描 `projects/*/project.json`。别名比较忽略大小写和首尾空格，但 `project_id` 必须精确。多个适配器命中同一别名时停止并列出候选，不猜测。新项目注册只依赖目录发现，不存在中央项目名单。

# Render Mode

只消费 `scripts/compile_resume_data.py` 生成的公开 `resume-data.json`，不接受手写项目 Bullet 绕过 Candidate/Claim 门控。若输入仍有待确认信息，编译必须失败，不导出最终 HTML/PDF。

## Template Selection

- 用户明确指定模板时优先使用指定模板。
- 未指定时使用 ASu 单栏高密度技术模板。
- 其他 18 个模板位于 `assets/vendor/asu-skills/assets/templates-html/`，通过模板编号或文件名选择。
- 母版和模板壳只读；先用 `scripts/render_resume.py <resume-data.json> <用户内容壳>` 渲染编译结果，再用 `scripts/build_resume.mjs` 生成自包含 HTML。
- 项目 Bullet 必须保持 `**主卖点摘要**正文` 输入形态；渲染器只把开头摘要安全转换为 `<strong>`，其余内容转义，下载版中不得出现字面量 `**`。

## Required QA

- HTML 可编辑、文本可选中复制，保存 HTML、照片替换和打印按钮可用。
- A4 分页稳定；工具栏、编辑边框和占位提示在打印时隐藏。
- 长姓名、邮箱、链接、标题和 Bullet 不溢出；链接在纸面仍能识别目的地。
- 单页优先形成完整闭环；多页非末页先填实，末页不存在可通过重排消除的大面积空白。
- PDF 使用 `scripts/export_resume_pdf.mjs`；导出后检查页数、A4 尺寸、可复制文本，并将各页渲染为图片做视觉验收。
- HTML/PDF 中不得出现源码品牌、Candidate/Claim/Artifact ID、STAR 标签、设计状态或待确认占位符。

不得通过缩小到不可读字号、重复内容、装饰或虚构指标填满页面。

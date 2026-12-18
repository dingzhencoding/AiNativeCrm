# Full Flow Mode

按最短依赖链执行：

1. `evidence-recap`：形成事实、阶段、个人边界和证据缺口。
2. 解析一个或多个项目适配器；每个项目单独生成 Agent Project Model。
3. `resume`：结合目标 JD 建立跨项目 Claim Ledger 和可贴内容。
4. 用户确认事实与措辞后进入 `render`；未确认内容只留在审计稿。
5. `interview predict` 生成风险问题和准备清单；只有用户要求时才开始 Grill。

`contributor` 不属于自动依赖。Full Flow 不 Fork、Push、提交 PR、发评论或执行其他外部写操作。多项目只连接能力成长线，不虚构共用代码、数据库、模型、服务或团队。

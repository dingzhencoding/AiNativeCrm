# Docker、部署与发布的事实边界

固定源码基线为 main `679e09e80878dff7b1c79b8537317b2b9e355331`。本次只检查源码；没有构建镜像、启动生产 Compose、运行 CI、迁移数据库或上线服务。

## Docker 与服务边界

应用 Dockerfile 使用依赖/构建/运行多阶段，打包 Next standalone、静态资源和 PDF 依赖，应用 runner 使用 nextjs 非 root 用户。Dockerfile.worker 是独立 TSX 运行镜像，含开发依赖且未设置非 root USER；不能声称所有容器都非 root 或都是多阶段。

生产 Compose 将 app、worker、scheduler 分离，配置重启、Worker 资源限制与探针。应用探针采用 TCP，避免依赖故障使入口被误判为容器失活；TCP 可连接不证明业务健康。开发 Compose 与生产 Compose 分开说明。

## 更新与运维生命周期

update.sh 支持目标版本、版本检查、默认备份、先 schema 后应用的更新顺序、镜像拉取或本地构建、健康等待和结果反馈。备份失败默认中止自动更新；交互继续和显式跳过备份是例外。backup/restore 脚本不等于自动回滚。

服务暂停/恢复与错误处理不是全局原子事务，不承诺零停机、全系统回滚或本次上线成功。能写设计和已有脚本能力，实际部署/恢复验收需单独运行留证。

## CI 与受控发布

ci.yml 在 PR 和 main push 上执行类型/lint、分片单测、shell 与数据库不变量检查，聚合任务核验各依赖状态。检查定义不等于当前流水线已通过。

publish-image.yml 当前仅 PR 与 workflow_dispatch 触发：PR 构建而不推送，人工 dispatch 才可发布，并检查应用及后台镜像启动结果。历史注释不能代替当前 YAML 触发器；不要写成每次 main 提交自动生产部署。镜像启动探针也不等于连接真实数据库的业务验收。

Cycle 暂按 CI/CD 理解。交付层可写源码已有门禁和版本流程；不把它们自动升级为自动 CD、生产稳定性指标或用户上线贡献。

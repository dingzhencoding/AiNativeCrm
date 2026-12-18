# Interview Q&A

题库是基座问题索引，不是最终答案。源码驱动模式必须先读取 `source-driven-qa.md`；回答用一段连贯语言讲清问题、目标、实现、取舍、结果/验证和局限，不显示 S/T/A/R 标签，也不机械拆段。

## R/Q Map

`R01 -> Q01.x`, `R02 -> Q02.x`, `R03 -> Q03.x`, `R04 -> Q04.x`, `R05 -> Q05.x`, `R06 -> Q06.x`, `R07 -> Q07.x`, `R08 -> Q08.x`, `R09 -> Q09.x`, `R10 -> Q10.x`, `R11 -> Q11.x`, `R12 -> Q12.x`, `R13 -> Q13.x`, `R14 -> Q14.x`, `R15 -> Q15.x`, `R16 -> Q16.x`, `R17 -> Q17.x`, `R18 -> Q18.x`, `R19 -> Q19.x`, `R20 -> Q20.x`, `R21 -> Q21.x`, `R22 -> Q22.x`, `R23 -> Q23.x`, `R24 -> Q24.x`, `R25 -> Q25.x`, `R26 -> Q26.x`, `R27 -> Q27.x`.

## Q01 自托管多渠道智能体工作台定位
- Q01.1 Miniclaw 和 CLI Agent、普通聊天机器人有什么本质区别？"自托管"到底意味着什么？
- 答：CLI Agent 是单次会话、聊天机器人是无状态问答，两者都撑不起团队长期使用的数字员工；Miniclaw 是自托管、Pi Agent Runtime（@earendil-works/pi-coding-agent 0.84.2）驱动的多渠道智能体工作台，TypeScript 全栈单体仓库四包协作（Node.js、Hono、better-sqlite3/SQLite、React 19、Zustand、Docker、Electron、WebSocket），Web/Electron 加飞书、Telegram、微信、QQ、钉钉、Discord、WhatsApp 七种 IM 统一接入，每个 Agent 有长期工作区、可审计的能力边界、全渠道触达三项核心资产；复用 Pi Agent Runtime 而非从零造轮子，把工程量集中在服务化编排层而非执行循环本身；自托管意味着数据和服务都在自己的机器上，不依赖第三方 SaaS 托管。局限是它不是托管云服务，部署运维由使用方承担；扩展方向是多实例部署与更多渠道接入。
- 降级与误区：不能把自托管说成"就是有个 Web 界面"，或把引擎说成 Claude Code/Claude Agent SDK——引擎是 Pi Agent Runtime；讲不深就只讲服务化定位、三项核心资产和为什么复用 Pi Agent Runtime，不展开每个包的内部结构。

## Q02 Agent-First 三层产品模型与身份哈希
- Q02.1 Profile、Workspace、Session 三层各自是什么？identity_hash 是怎么算出来的？
- 答：要解决多用户场景下 Agent 身份、隔离边界与会话记录概念混杂的问题。实现是四张核心表支撑的三层产品模型：`agent_profiles` 顶层身份与策略所有者，`workspaces` 文件系统隔离边界（folder 名受 `^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$` 正则约束防路径穿越），`workspace_runtime_sessions` 仅是执行记录，`workspace_agent_profiles` 做绑定；身份变更的可审计传播靠四段提示词+运行策略+名称共同计算的 `identity_hash` 加递增 version。设计原因是"身份→边界→记录"各层正交独立演进——Session 表刻意不叫 sessions 防被当成第二个产品级 Agent，runtime_policy 刻意比完全资源所有权更窄，Provider 与凭据始终由系统统一管理。局限是三层概念对新手有学习成本；扩展方向是策略层支持更细的按租户定制。
- 降级与误区：不能把三层都说成"聊天记录"，或认为 Session 表只是少了个字段——它的命名是刻意的产品语义决策；讲不深就讲三层职责边界、identity_hash 的输入构成和 Session 命名的原因，不展开所有表结构细节。

## Q03 四层职责边界架构
- Q03.1 为什么 Backend 不解释 Prompt、Pi Runner 不连数据库？为什么不走网络 API 连接 Runner？
- 答：要解决编排与执行耦合导致无法替换执行环境的问题。实现是职责正交的四层切分：Backend 是唯一有状态中枢，管认证、SQLite、队列、调度、授权但不解释 Prompt；Pi Runner 无数据库连接、不监听端口、不持有业务数据，只做 Agent 执行循环；Workspace 是文件真相唯一锚点；客户端零令牌存储，一律 Cookie 化 HTTP+WebSocket。Runner 与主进程用 stdin/stdout/IPC 目录三条通道替代网络 API 连接，Docker 只隔离执行环境而不替代授权层，IPC 真相目录放在宿主侧再挂载进容器。设计原因是每层"明确不做的事"构成可替换性边界——执行载体可透明替换而不动编排层；三条进程通道避免了在容器里开网络端口的攻击面。局限是 Backend 单点集中了较多职责（index.ts 编排巨石）；扩展方向是编排层进一步模块化。
- 降级与误区：不能把 Docker 说成安全边界的全部——授权判定始终在 Backend 层，容器只是执行环境隔离；讲不深就讲四层各自的边界和"明确不做的事"，不展开依赖注入的具体回调清单。

## Q04 服务启动编排与崩溃恢复主流程
- Q04.1 进程重启后怎么保证消息既不重复也不丢？启动顺序为什么是"先恢复状态、再开端口、最后连渠道"？
- 答：要解决进程重启后内存态丢失导致消息重复或静默丢失的问题，核心哲学是"SQLite 是唯一可信状态源"。实现是确定性启动序列：先 `loadState()` 从 router_state 恢复全局拉取游标与每会话 next-pull/committed 双游标并做僵尸状态清理，再早启 Web Server（保证前端认证 API 不被飞书就绪状态阻塞），最后 deferInbound 挂起下连渠道并完成 Inbox/Outbox/流式卡/IPC 四连对账后才 resumeDeferredInbound 放行入站。next-pull 与 committed 双游标刻意不许互相合成——崩溃可能发生在 IPC 回执提交前就推进了 next-pull，拿它当 committed 会静默丢消息，宁可重放。停机是五阶段优雅序列：先停物化（stopSchedulerLoop）、再关队列（queue.shutdown 15s）、终结流式卡片后才断渠道传输（Phase 2 与 disconnectAll 并发曾是孤儿流式卡片的根因，这个顺序是修 bug 的产物）。整体投递语义是 at-least-once 重放优于 at-most-once 丢失。局限是对账窗口内的重复投递需要下游幂等兜底；扩展方向是把对账循环的观测面做得更可视化。
- 降级与误区：不能以为重启后从内存队列恢复——没有任何队列语义活在内存里，全部靠 SQLite 游标重建待办集合；讲不深就讲"先恢复状态、再开端口、最后连渠道"的顺序理由和双游标不互合成的原因，不背五阶段的每一步。

## Q05 Pi Runner stdin/stdout 协议与文件系统 IPC
- Q05.1 为什么用文件系统而不是网络做跨进程通信？stdout 分帧为什么不用 END 字符串定界？
- 答：要解决 Runner 子进程与主进程通信依赖网络服务导致的部署复杂问题。实现是三条零网络通道：stdin 一次性引导完整 ContainerInput JSON 至 EOF（HMAC 签名密钥等秘密只经此下发）；stdout 以 `---MINICLAW_OUTPUT_START---/END---` 标记分帧，但解析不用 END 字符串定界而是括号深度匹配（`findJsonObjectEnd`）从 JSON 结构本身推导终点——回复文本里可能出现字面量标记字符串会欺骗按字符串扫描，缓冲溢出时截断到最后一个 START 标记重同步。文件系统 IPC 目录承载跟进消息与 `_close/_drain/_interrupt` 三哨兵（立即退出/跑完再退/温和中止当前查询），检测是 fs.watch 50ms 防抖加 5000ms 后备轮询兜底防 inotify 丢失；steering 靠 stream.push 把新消息注入正在运行的 SDK 流；MCP 外呼用"写请求文件+轮询结果文件"握手，`wx` flag + 0600 权限写临时文件后 rename，500ms 轮询只吞 ENOENT 修复 TOCTOU。设计原因是文件系统天然提供崩溃持久性与跨容器可见性（bind mount 共享 inode），不是性能。局限是依赖共享文件系统前提，纯远程执行场景需额外适配。
- 降级与误区：不能说"文件系统比网络快"——选型理由是持久性与跨边界可见性；讲不深就讲三条通道的分工和三个哨兵语义，不展开分帧解析器的重同步实现。

## Q06 Host/Container 双执行模式与暖 Runner
- Q06.1 为什么 Host 权限每次 spawn 前都要重查数据库？超时公式 idleCloseMs/watchdogMs 为什么能排除竞态？
- 答：要解决单一执行模式无法兼顾权限实时性与隔离安全性的问题。实现是三层裁决链：Workspace 行 `execution_mode` 非法值失败关闭回退 container → `hasCapacityFor` 容量准入（Container 受 maxConcurrentContainers 默认 20 与计费配额约束，Host 零应用层限流）→ Host 模式 spawn 前最后一刻过 `canExecuteOnHost` 活体权限门，重新读库复查 owner 的 admin+active 状态——"持久化的 host 工作区不是授权授予"；Container 每次 `docker run -i --rm` 非 root 降权。超时公式是 `idleCloseMs=min(executionTimeout,idleTimeout)`、`watchdogMs=max(...)+15s`，优雅回收严格先于看门狗——源自两默认值同为 30 分钟时计时器重置顺序使 watchdog 确定性误杀健康会话的真实事故，公式从数学上排除了这种竞态。暖 Runner 在最终回复送达后不关进程，下一条消息直接 IPC 注入跳过冷启动（带 Bot 身份指纹护栏，凭证不匹配写 _drain 排水走冷启动）；卡死恢复带 TOCTOU 身份重验证；exit code 137 连续两次自动清会话打破 OOM 死循环。局限是 Host 模式的进程数理论上仅受 OS 限制；扩展方向是更细的资源配额。
- 降级与误区：不能把双模式理解成"本地 vs Docker 的性能差别"——本质是权限模型（活体特权 vs 容器隔离）的差异；讲不深就讲两种模式的裁决链和活体特权的含义，超时公式至少说出"watchdog 恒晚于优雅回收"这层结论。

## Q07 七渠道统一适配器与流式卡片降级
- Q07.1 七个平台能力差异那么大，为什么做成可选方法而不是强行抹平？
- 答：要解决七个异构 IM 平台接入导致 Agent 核心耦合渠道 SDK 的问题。实现是适配器模式：约 50 行的 `IMChannel` 统一契约只含 connect/disconnect/sendMessage/setTyping/isConnected 最小集合，流式卡片等差异能力作为可选方法显式建模；寻址用前缀 JID（`CHANNEL_PREFIXES`），Web 天然是第八个渠道；七渠道各自封装 Connection 工厂（飞书 Lark WSClient、Telegram grammY、微信 iLink、QQ Bot API v2 Gateway、钉钉 dingtalk-stream、Discord discord.js、WhatsApp Baileys），由 `feedStreamEventToCard()` 单一入口驱动四种流式控制器。飞书流式卡片是三级降级：Level0 streaming_mode 打字机 70ms/字符 → Level1 CardKit 全量替换 ≥1000ms → Level2 传统 patch；入站侧有 LRU 去重缓存（1000 条/30 分钟）与 evaluateChannelAdmission 四态准入。必须强调渠道能力差异红线：微信仅 P2P、WhatsApp 为个人号逆向协议有封号风险、QQ 流式仅 C2C 私聊、Discord 流式默认关闭。新增渠道只需实现控制器即可接入现有管线。局限是可选能力意味着不能假设七渠道功能完全一致；扩展方向是新渠道按契约增量接入。
- 降级与误区：不能说"七个渠道功能完全一致"——这是红线，能力差异是显式建模的产品事实；讲不深就讲最小契约+可选能力的建模思路和飞书三级降级，不逐渠道背 SDK 细节。

## Q08 多账号管理与绑定边界
- Q08.1 同一平台多个 Bot 并存时，系统怎么区分"这条消息属于哪个 Bot、该归属谁"？
- 答：要解决同一平台多 Bot 并存与外部聊天归属混乱的问题。实现是账号作用域 JID 地址代数：`parseChannelAddress` 解析 `provider:chatId#account:id#thread:id#root:id` 四个正交维度，多账号区分靠结构而非约定；绑定是三层模型——channel_accounts 账号持加密凭据引用、registered_groups 声明聊天归属、channel_mounts 归一化投影；每个入站回调先过 `inboundAllowed()` 门控再做闭包包装的 `scopeChannelJid` 作用域注入。归属判定有 `/pair` 配对码五重校验与 `owner_claim_source` 五级信任阶梯（configured/trusted_direct/explicit/auto_feishu/transfer_reset)；凭证转移要做信任隔离（白名单清空、受众收紧 owner_only），多 Bot 共存与凭证转移的判别依据是前任属主同类型渠道是否仍有活跃连接；`resolveStickyChannelOwner` 提供会话粒度粘性，不允许第一条消息的话题 ID 永久锁死回复锚点。局限是归属判定的信任阶梯依赖配置纪律；扩展方向是更细粒度的委托授权。
- 降级与误区：不能把 JID 说成"一个聊天 ID 字符串"——它是四个正交维度的结构化地址，多账号隔离全靠它；讲不深就讲四维地址结构、三层绑定和信任阶梯的存在，不背每一级的判定细节。

## Q09 可靠性四账本状态机（Inbox/Turn/Outbox/StreamingCard）
- Q09.1 为什么 sending 阶段之后的超时不能当失败重试？uncertain 和 failed 的本质区别是什么？
- 答：要解决 IM 消息在异步投递中重复、丢失或结果不可知的问题。实现是 SQLite 四账本（schema v60 引入 channel_inbox/channel_cursors/turn_runs/channel_outbox/streaming_cards）加租约 fencing：channel_inbox 以 UNIQUE(provider, account_id, external_message_id) 全局去重，落库失败拒绝降级为易失执行；turn_runs 以确定性身份创建即去重——`runId = turn_<sha256(logicalKey) 前 32 hex>`，logicalKey 为 `channel-turn-v1:provider:accountId:externalMessageId:agentId`，`createChannelTurnRun` 用 INSERT OR IGNORE 加冲突校验保证同一外部消息无论重放多少次命中同一行；channel_outbox 以 UNIQUE(turn_run_id, ordinal)+payload_hash 构成幂等键，按 pending→claimed→uploading→uploaded→sending→delivered 分阶段持久化；streaming_cards 以 revision CAS 保证每 turn 至多一张活跃卡。源码层面三道关键防线：其一 `sending` 之后的普通异常一律 fence 为 uncertain——普通超时/断连不能证明 Provider 拒绝了消息，只有 `DefinitiveChannelDeliveryError`（Provider 显式拒绝）才允许进重试或失败，uncertain 冻结整个 Turn 直到人工裁决（monitor 路由提供 GET `/api/status/channel-outbox/uncertain` 列表与 POST resolve 端点，裁决以 revision CAS 提交且失败绝不盲目重试）；其二重放抑制 fence——`interruptChannelTurnRunWithDeliveredEffect` 在新认领前检查该 run 名下是否已有 delivered Outbox 行或 completed 卡片，堵住"Provider ACK 已持久化但 Turn 未完成"的崩溃窗口；其三完成双重保险——运行时内存层拒绝存在 uncertain 兄弟行的完成请求，底层 `completeChannelTurnRun` 的 SQL 再拦一次非终态子行。租约 fencing token 单调递增，过期 worker 一切写入静默失配进入 fenceLost 分支；对账遵循 boot epoch fence（live 定时器只碰启动前创建的行，防止 15s 循环误杀健康长回复）与缺失身份即人工对账。哲学浓缩为三句话：先落库再动手、不确定即冻结、恢复尊重租约。有 schema v60 迁移测试与 ChannelDeliveryProcessCrash 故障注入测试背书。局限是 uncertain 积压需要人工裁决吞吐；扩展方向是裁决面的批量操作与告警集成。
- 降级与误区：不能把 uncertain 当成"一种失败重试前的中间态"——它是显式的"副作用结果不可知"，自动重放被禁止；讲不深就讲四账本分工、uncertain 与 failed 的区别和三句哲学，源码细节讲到 fencing token 单调递增即可，再讲不稳就降到 R10 的串行队列，最后降到 R07 的渠道适配器。

## Q10 会话串行队列与 Runner 生命周期
- Q10.1 为什么 Host 模式刻意不做应用层限流？用户中断为什么要保留退避进度？
- 答：要解决同一会话并发触发多个 Runner 导致重复回复与孤儿容器的问题。实现是基于序列化键车道模型：JID 按 `{folder}#{agentId}` 解析到 Workspace folder，共享 folder 的兄弟 JID（如 Web 会话与绑定的飞书会话）同一条串行车道；GroupQueue 四道入队门控——终态丢弃、变更暂停（MutationPauseToken）、活跃检查（命中时向活跃 Runner 写 `_drain` 哨兵促其尽早退出）、容量检查。Host 不做应用层限流的原因写在注释里：空闲暖会话若占一个全局槽位，会把无关话题阻塞长达一个 IDLE_TIMEOUT，序列化键已足够保证同会话串行。失败重试指数退避（MAX_RETRIES=5、BASE_RETRY_MS=5000），退避到期后重走标准入队路径天然尊重容量限制；活性追踪是双时钟——activity clock 随普通输出刷新，IPC 债务时钟 ipcOwedSinceAt 只随注入起点走、不受普通输出刷新，只有查询真正完成才清零。卡死恢复管线是候选快照→CPU 探针（仅 Host，遍历 ps 进程树）→六字段身份指纹 TOCTOU 重验证→保守但有硬上界的决策。终止原语分级：`clearRetryTimer` 清定时器并把 retryCount 归零，`cancelRetryTimer` 只取消定时器保留进度——interruptQuery 特意用后者，否则一次用户中断就让积累的退避归零，陷入对同一失败请求的死循环重试；restartGroup 的分级终止时限是 `_close` 哨兵 2 秒优雅窗口 → docker stop 15 秒上限 → 强杀。局限是容器模式的卡死探测无法观测容器内 CPU，只能保守缓刑。
- 降级与误区：不能认为"加个锁就行"——串行化的边界是 folder 序列化键而非 JID 本身，且恢复过程必须无副作用；讲不深就讲车道模型、四道门控和两个定时器清理函数的语义差异，CPU 探针细节讲不稳就只说"有硬上界的保守恢复"。

## Q11 IM 命令系统与 Owner 门控
- Q11.1 为什么命令权限要做成纯数据集合？/clear 为什么 IM 和 Web 的鉴权路径不一样？
- 答：要解决 IM 群里命令权限失控与命令副作用重复执行的问题。实现是双层命令体系：内置命令在管线前拦截短路，永不到达 Agent Runner；插件 DMI 命令展开为 Prompt 正文。权限是纯数据集合 `OWNER_REQUIRED_IM_COMMANDS`（clear/bind/unbind/new/sw/spawn/release_owner 七个变更类命令强制 `senderImId===owner_im_id`），私聊自动认领靠结构性 JID 判定 isDirectMessageJid——它"一向失败"的设计保证群组永不会被误读为私聊；命令持久化检查点四状态 executing/pending_reply/sending_reply/reply_acknowledged，停在 executing 或 sending_reply 即停止自动重试转人工核对，实现副作用恰好一次。/owner_mention 刻意排除在中央门控外，因为它是无主群组唯一的引导路径。两条不变量：释放必须把 activation_mode 从 owner_mentioned 降级 when_mentioned（否则 Bot 永久沉默），认领绝不触碰激活策略；/clear 五步重置推进 lastAgentTimestamp 游标防止旧上下文复活。IM 与 Web 对 /clear 是"语义统一鉴权分治"：IM 走 Owner 门控，Web 走 canModifyGroup ACL。局限是命令集变更需要同步多处检查点；扩展方向是命令审计面板。
- 降级与误区：不能以为鉴权逻辑散在各处——门控是中央纯数据集合，分治的只是入口而非规则本体；讲不深就讲双层命令体系、OWNER_REQUIRED_IM_COMMANDS 和两条不变量，不逐条背七步重置。

## Q12 ACL 权限矩阵与无 Admin 旁路
- Q12.1 admin 凭据泄露为什么不能横扫全部租户？404 反枚举牺牲了什么？
- 答：要解决传统 RBAC"角色即通行证"带来的单点凭据泄露风险。实现是双维度授权模型：系统能力与资源归属分离，六个系统权限位经 `hasPermission()` 判定且 admin 捷径仅限系统级；canAccessGroup/canModifyGroup/canDeleteGroup 三函数函数体不读 role 字段，admin 在工作区层没有任何旁路代码路径。八层权限栈覆盖 REST/WebSocket/IM/MCP-IPC 四入口同源裁决。资源级 404 反枚举让不存在与无权返回同样的响应，代价是牺牲了"403 提示资源确实存在"的调试便利。task-acl 对 `isAdminHome` 刻意排除，防定时任务内容跨租户植入——这是"能力 vs 范围"的分界线：跨群消息 admin Home 放行，定时任务不放行，因为后者携带可注入内容。break-glass reset-owner 解决属主流失后的死锁回收。局限是双维度模型的心智负担高于简单 RBAC；扩展方向是资源级授权的策略表达式化。
- 降级与误区：不能说"admin 权限大所以能看所有工作区"——工作区层的三个 can* 函数根本没有 role 分支；讲不深就讲双维度拆分和无旁路的实现方式，八层权限栈能点到四个入口即可。

## Q13 容器沙箱三防御轴（身份/文件系统/密钥）
- Q13.1 容器内 Agent 会执行任意代码，逃逸和泄露风险是怎么收敛的？root 引导窗口为什么不得不保留？
- 答：要解决 LLM Agent 在容器内执行任意代码的逃逸与泄露风险，原则是 fail-closed：任何无法验证的状态都拒绝放行。实现是三条正交防御轴。身份轴：镜像基于 node:24-slim 但刻意不设 `USER node`——bind mount 的所有权修复需要 root，entrypoint.sh 以 root 启动后第一行可执行代码是 umask 0077，加载固定镜像内路径 `/app/session-permissions.sh`（root 助手不接受任何运行时可配置路径，防宿主注入环境变量劫持 root 阶段），完成卷权限修复后经 `setpriv/runuser -u node` 降权，业务代码从未以 root 运行一条指令；prompt 资产构建期 chown root:root 并压到 0555/0444，即使任意代码执行也无法改写驱动自己的提示词；主机身份探测五模式（direct/rootless/virtualized/host-root/userns）：userns 形态宁不支持也不开洞直接拒绝启动，探测返回 unknown 即 fatal "refusing to start"，探测结果不做缓存——Docker context 与 daemon 安全选项可能变化，复用旧的 direct 结果会绕过 rootless/userns 的 fail-closed 处理，所以每次 docker run 前重新探测。文件系统轴：mount-allowlist 白名单是部署方策略而非用户配置项，工作区创建时+docker run 前双重校验（validateAdditionalMountsStrict 原子性，任一条目非法整体拒绝）；内置 DEFAULT_BLOCKED_PATTERNS 覆盖 `.ssh/.gnupg/.aws/.kube/.docker/credentials/.env/id_rsa` 等 18 类敏感组件，黑名单"默认叠加"语义保证策略作者只能追加不能移除基础防护；docker.sock 由组件级正则硬否决——挂进去等于交出宿主 root；容器内权限 watcher 不按名字打开不可信路径，而是 fstatSync 记录固定根的 (device, mnt_id) 边界后经 /proc/self/fd 模拟 openat 语义逐层下钻，打开标志恒带 O_NOFOLLOW 防 symlink TOCTOU。密钥轴分三种载体各防一类威胁：静态存储用 AES-256-GCM 加密落盘（随机 12 字节 IV、解密前强制 setAuthTag），主密钥首次生成用 `wx` flag 写临时文件后 link(2) 原子发布——link 是 no-replace 操作不会覆盖另一进程竞速创建的密钥；注入通道用 per-runtime env 文件 0600 只读挂载到 /workspace/env-dir 而非 `-e` 变量，避开 /proc/<pid>/environ 与进程列表暴露；运行期高价值秘密（Workspace Memory 的 HMAC 签名密钥）只经 stdin 引导载荷下发。局限是 root 引导窗口仍存在于每次启动的瞬间，靠固定路径助手与变量遮蔽压缩攻击面；扩展方向是 rootless 容器全覆盖。
- 降级与误区：不能把三轴混为一谈，或以为"Docker 隔离了就安全"——身份、文件系统、密钥拦截的是三类不同威胁；讲不深就讲三轴分工、fail-closed 原则和黑名单默认叠加的含义，源码细节讲不稳就降到认证 Cookie 层（timingSafeEqual/__Host- 前缀），再不行降到 ACL 无旁路设计。

## Q14 定时任务调度器（V2 Occurrence 物化）
- Q14.1 物化模式具体消灭了哪几类经典 bug？为什么周期任务重启后记 missed 不补跑而一次性任务必达？
- 答：要解决多实例部署下定时任务重复执行、重启丢跑或补跑雪崩的问题。实现是双层数据模型：scheduled_tasks 定义表的 `next_run` 字段兼任调度游标与乐观锁；每次触发由 materializeTaskOccurrence 在单事务内完成三件事——`WHERE next_run=?` 条件更新锁定义行、插入 `occurrence_key=taskId:scheduledFor` 唯一行的 task_runs 运行实例、原子推进游标；definition_snapshot 冻结执行瞬间配置隔离编辑竞态。这一个事务消灭三类经典 bug：双调度重复物化（唯一约束）、物化成功但游标未推进的死循环（同事务保证）、编辑竞态（游标已被改则整个物化放弃）。执行侧租约 lease_owner/lease_token 单调递增 fencing，心跳 TASK_RUN_LEASE_MS/3 续租，续租失败立即中止防僵尸双跑；已开始执行（markStarted 之后）的租约过期判 failed 不重放——外部副作用不可知，这是 at-most-once 取舍。重启语义差异化：shouldSkipBackfill 判定触发时刻早于进程启动时刻的周期任务一律记 missed 不补跑（时效已失），一次性任务是显式承诺必达；慢任务背压选择"跳过+可审计"而非排队雪崩——上个 occurrence 仍在非终态时本次直接落 missed 终态行并照常推游标，由部分唯一索引兜底每任务至多一个非终态运行。通知账本 skipStore 防重试时重复写工作区刷屏。组合语义是 at-least-once 投递 + at-most-once 执行。局限是一次性任务的必达依赖调度器最终存活；扩展方向是分布式协调的外置。
- 降级与误区：不能把 V2 物化说成"定时器到点就跑"——一切执行都是可审计的 task_runs 行，定义与运行实例分离；讲不深就讲游标化+实例化+差异化恢复三个关键词，租约细节讲不稳就只说"token fencing 防过期写入"。

## Q15 四段 Prompt 体系与上下文预算
- Q15.1 token 估算为什么取"字节÷4"和"非 ASCII 码点数"的较大值？块哈希和计划哈希分别追踪什么？
- 答：要解决自定义 Agent 人设缺乏结构化约束与静态上下文撑爆模型窗口的问题。实现是四段正交 Prompt（IDENTITY/SOUL/AGENTS/TOOLS，每段上限 20000 字符，IDENTITY 与 AGENTS 必填）与最多 12 个块的 PromptPlan 固定块序组装，每块带 id/version/scope/owner/condition 五维元数据；块级 SHA-256 追踪单个块内容是否漂移，计划级 SHA-256 追踪整份装配结果，经 context_audit 事件回传实现"所见即所用"。三层上下文预算防线：SDK init 前零依赖 token 预检（50K 告警/100K 抛 prompt_plan_invalid）、init 后 getContextUsage 启动评估（阈值随模型窗口缩放）、自动压缩百分比策略 50-90 区间。估算公式取 max(字节数÷4, 非 ASCII 码点数)，因为中文 UTF-8 约 3 字节/字，单看字节会低估 token 数。append 与 replace 模式的边界：replace 也无法移除平台运行时指令——这是刻意的安全底线。局限是 AGENTS 段是声明性工作规则不是可执行编排引擎；平台无 RAG/向量检索能力，Memory 依赖结构化存储+FTS。扩展方向是预算策略按模型自适应调优。
- 降级与误区：不能把四段说成"一个长提示词拼起来"，或暗示有向量检索——没有 RAG，检索是 FTS 关键词路线；讲不深就讲四段职责、双层哈希的意义和三层预算防线，估算公式记住"取较大值防中文低估"即可。

## Q16 Skills/MCP/Plugins 能力解析管线
- Q16.1 六层来源为什么这么排？清单哈希为什么刻意不含 command/args/env？
- 答：要解决 Agent 能力来源混杂、同名冲突与禁用残留不可审计的问题，思路是把"这个 Agent 这一轮能用什么"收敛为一次确定性计算。实现分三段。Skills 六层优先级 builtin<host<project<managed<workspace<plugin（EffectiveSkillSource 枚举，buildClaudeContextPlan 组装）：内置最底保证基础能力在场，插件最高因为随启用显式注入；禁用定义不做墓碑——SKILL.md 改名 .disabled 后在评估优先级之前就移出竞争，绝不会挡住低层同名启用版本；胜出者记录 overrides 被遮蔽明细，每个排除都有 disabled/profile_filtered/shadowed 三选一的明确原因。清单指纹由 hashSkillDirectory 递归遍历整个 Skill 目录（含 symlink 记录）后对策略+选中项+overrides+排除项整体做 SHA-256——任何一个字节变化哈希即变。MCP 五路合并（host/workspace/system/user/plugin）：system 层缺省 fail-closed 为 admin_only（loadManagedMcpLayers 的 restrictedSystemIds 机制，除非调用方验证过活跃管理员并显式传入 allowAdminOnlySystemMcp 否则一律剔除）；settings.json 以 replaceMcpServers:true 全量替换写入，防取消勾选的服务器从上一轮残留。Plugins 导入-快照-物化三段流水线：市场导入按内容哈希写入 versions/{sha256}/ 不可变快照（相同哈希导入是 no-op）；materializeUserRuntime 用 reflink 隔离 inode 物化到用户运行时树，防宿主模式下 bypassPermissions 的 Agent 写操作污染共享目录；刻意不做同步 GC，避免删除旧快照与仍在读取它的活容器竞态。源码层还有两个并发防御：withCapabilityScopeLocks 按词法排序获取 system 与 user:{id} 两把进程内锁防死锁，mutateCapabilityAroundRuntimeQuiesce 先精确计算哪些活跃 Runner 会观察到变更、暂停这些队列、提交变更、删受影响 SDK 会话缓存后再恢复；若原子 rename 后提交失败则安装运行时安全门让相关组保持阻塞——宁可拒绝服务也不让旧快照进下一轮。orphaned-skills 时间戳隔离区保住上一个 Agent 运行中自己创建的真实 Skill 目录不被销毁，供审计告警。局限是六层模型的心智成本与解析开销随来源数增长；扩展方向是预览界面覆盖更多冲突解释。
- 降级与误区：不能以为禁用一个 Skill 就全局消失——禁用只在它所在的层生效，低层同名版本仍然胜出；讲不深就讲六层排序理由、内容指纹和 replace 写入防残留，并发锁细节讲不稳就降到 R15 的 PromptPlan 元数据层。

## Q17 Workspace Memory v2 知识库与并发安全
- Q17.1 双 revision CAS 怎么防丢更新？能力签名为什么要一次性消费？
- 答：要解决跨会话知识沉淀缺乏长期存储层与并发编辑冲突的问题。实现上：fact/decision/lesson/open_loop 四种知识类型由 TS 类型与 CHECK 约束双层限定；store/item 双 revision compare-and-set 使并发编辑返回 409 revision_conflict 而非静默覆盖；idempotencyKey+SHA-256 requestHash 请求指纹实现幂等重放；tombstone 软删除保留"谁在何时为何忘记"的审计链；检索用 FTS5 trigram+bm25 加权，短查询降级 LIKE 适配中文。写入防伪造靠仅经 stdin 下发的 32 字节 HMAC-SHA256 能力签名，校验用 timingSafeEqual 且一次性消费防重放；快照以 `<workspace_memory_snapshot trust="historical_data">` 包裹声明"历史数据非指令"，防记忆内容里的提示注入。Memory 与 Session 历史三层隔离——忘记一条 Memory 不会删聊天记录；Scheduled Run 与子代理只读由 memoryWriteEnabled 三层防御纵深保障。设计原因是记忆是不可伪造的高价值资产，签名+一次性消费把伪造成本提到密码学级别。局限是 FTS 检索对语义相近但用词不同的查询召回有限（无向量能力）；扩展方向是检索加权调优。
- 降级与误区：不能把 Memory 当成"对话历史的摘要"——它是独立的结构化存储层，与 Session 记录互相独立演进；讲不深就讲四种知识类型、CAS 防丢更新和签名一次性消费的理由，FTS 细节不展开。

## Q18 用量统计与订阅计费体系
- Q18.1 半小时计价桶解决什么问题？为什么配额按真实 workspace 创建者校验而非操作发起者？
- 答：要解决多成员模型调用成本不可审计与计价精度漂移的问题。实现是事件溯源账本驱动的四层计费管线：Runner 侧以高水位差值采集 token 增量；eventId 幂等去重加 SHA-256 确定性指纹（刻意排除 costUSD，否则计价调整会让同一事件产生不同指纹破坏幂等）；确定性计价表最长模式优先匹配五种 token 分类，UTC 半小时计价桶使桶内增量之和恰等于整桶一次取整——小调用各自向上取整产生的亚分会桶内相互抵消，实现亚分无损；recordUsageEventBatch 单事务原子写事件/明细/日月配额/钱包扣费四本账，任一失败整体回滚；checkBillingAccess 三态拦截前置在三入口闸门。配额按真实 workspace 创建者校验而非操作发起者，因为成本归属跟着资源所有者走，操作者可能只是协作者。"先落账再广播"保证 Web 与飞书卡片的实时金额和事后统计同口径。月度对账允许 6 小时漂移，超过 $0.01 以日聚合修正兜底。局限是确定性计价表需要随供应商价目维护；扩展方向是预算告警的前置化。
- 降级与误区：不能以为实时显示的金额是另算的一条链路——广播的数据就来自刚落账的同一笔事件；讲不深就讲事件溯源、半小时桶和单事务四本账，指纹排除 costUSD 的细节可视提问深度取舍。

## Q19 SQLite Schema 版本化与三层迁移
- Q19.1 三层迁移各处理什么变更？备份门控为什么安排在 WAL 开启之前？
- 答：要解决单文件 SQLite 长期演进中 schema 变更破坏存量数据的问题。实现是三层迁移：38 张 CREATE TABLE IF NOT EXISTS 幂等建表处理结构存在性；ensureColumn 近百处幂等补列把加列从版本门控中解放出来（小变更不必每次都写迁移版本）；版本门控数据迁移用事务包裹处理需要数据转换的变更，assertSchema 结构断言 fail-fast，当前演进至 CURRENT_SCHEMA_VERSION = 69。v39 以上升级强制 VACUUM INTO 预迁移备份，quick_check 校验失败即中止启动并清理半成品；refusing downgrade 拒绝旧代码打开新库；WAL+synchronous=NORMAL 实测 21 倍写入提升。备份门控安排在 WAL 开启之前，是为了确保 VACUUM INTO 读到的源库未被本进程改动——备份的必须是磁盘上的原始状态。版本头字面量钉死测试故意不用常量，防止有人顺手把常量+1 就绕过了"必须写真迁移"的纪律；逐版本迁移回归测试坚持"真启动"而非 mock DDL，因为 mock 无法暴露真实 SQLite 行为差异。局限是大库 VACUUM 有时间与磁盘开销；扩展方向是迁移耗时的可观测性。
- 降级与误区：不能把 ensureColumn 说成"另一种迁移框架"——它恰恰是为了让加列这类小变更绕开版本门控的重量流程；讲不深就讲三层分工和 VACUUM INTO 备份门控的位置理由，版本数记住"当前 69"即可。

## Q20 Web API 路由体系与 WebSocket 服务面
- Q20.1 为什么认证逐路由追加而非全局中间件？CSWSH 是什么、浏览器为什么防不了它？
- 答：要解决 HTTP API 与实时推送职责混杂、第三方静态服务能力不足的问题。实现基于 Hono：19 个子模块自建 Hono 实例按前缀 `app.route()` 挂载，Zod Schema 驱动校验；认证逐路由显式追加使公共端点（如登录、健康检查）天然豁免，不需要全局中间件再加白名单。静态资源三层分级：自研 conditionalStatic 弱 ETag 补齐 @hono/node-server serveStatic 不支持条件请求的缺陷，assets/fonts 一年 immutable，SPA shell 强制 no-cache 保发版即生效。WebSocket 因 upgrade 握手绕过 Hono 而重建平行检查序列，Origin 校验防 CSWSH（跨站 WebSocket 劫持）——浏览器发起 WS 握手不发 CORS 预检，恶意页面可以带着受害者 Cookie 连上来，所以必须在握手时自行验证 Origin；maxPayload 从 100MiB 收紧到 8MiB 防单帧 OOM；safeBroadcast 的 null 白名单默认拒绝所有人，fail-closed 宁漏发不泄漏。局限是平行检查序列与 HTTP 中间件存在语义重复维护成本；扩展方向是握手检查的共享化。
- 降级与误区：不能以为浏览器同源策略天然保护 WebSocket——WS 没有 CORS 预检这道闸，Origin 校验是应用层自己的责任；讲不深就讲 Hono 选型理由、逐路由认证的取舍和 CSWSH 的原理，ETag 细节不展开。

## Q21 认证与会话安全（HMAC 签名 Cookie）
- Q21.1 HMAC 签名 Cookie 到底防的是什么威胁？WebSocket 为什么不能复用 Set-Cookie？
- 答：要解决数据库泄漏后 raw session token 可被冒用登录的问题。实现上：DB 仅存 crypto.randomBytes(32) 生成的十六进制 token，下发的 Cookie 值是 token.HMAC-SHA256(token, secret) 拼接——拖库拿到 token 也造不出合法签名值；比较用 timingSafeEqual 防时序攻击（普通字符串比较在首个不匹配字符提前返回，响应时间差可被用来逐字节推断签名）；HTTPS 场景启用 `__Host-` 前缀 Secure Cookie，借浏览器强制约束防子域劫持；HttpOnly+SameSite=Strict+30 天。登录接口三重防线：用户名+IP/全局用户名双层速率限制（后者阈值 4 倍对抗分布式撞库）、对不存在的用户也跑完整 bcrypt.compare 抹平时差、logAuthEvent 成功失败都审计。legacy 未签名 Cookie 开关默认关闭，兼容期结束后应彻底移除。WebSocket 的 upgrade 握手不走 Set-Cookie 流程，补偿措施是握手时平行校验 Cookie；管理员重置密码后已建立的 WS 连接在下一条消息被 close(1008) 踢出。局限是 secret 泄漏会使签名防线失效，secret 管理是前置条件；扩展方向是会话吊销列表。
- 降级与误区：不能说"加密了就行"——这里防的是拖库后的冒用与时序侧信道，不是传输加密；讲不深就讲 HMAC 签名的威胁模型和常量时间比较的原理，速率限制参数不背数值。

## Q22 React 19 前端架构与流式渲染性能
- Q22.1 高频流式 delta 远超渲染帧率时怎么不卡？切换会话为什么是 O(1)？
- 答：要解决高频流式 delta 远超渲染帧率导致页面卡顿的问题。实现上：16 个领域 Zustand store（约 8800 行、零中间件，chat.ts 约 4435 行），按 chatJid 键控的扁平 Record 建模——切换会话是 O(1) 的键查找，其他会话的状态原样驻留不销毁；窄 selector 单字段订阅纪律控制重渲范围；requestAnimationFrame 合帧批量提交（pendingDeltas 缓冲，每动画帧至多一次 setState），合帧时按 run 区分防跨 run 串话；路由级 React.lazy 代码分割 19 个懒加载页面，ChatPage 记忆化预热；WsManager 单例指数退避重连（1s 起步 30s 封顶、认证失败直接跳登录、online/offline 感知）。两级 WebSocket 订阅拓扑里 run 生命周期事件必须放全局层，因为未读计数不能依赖用户停留在会话页。设计原因：Zustand 的领域拆分+selector 模式比 Redux 单一 store 更贴合"多会话并行流式"的更新形态。局限是 chat.ts 体量大需要持续拆分；扩展方向是虚拟化列表覆盖更长的历史。
- 降级与误区：不能把流畅归因于"React 19 快"——核心是 rAF 合帧与扁平键控把 setState 频率和范围都压了下来；讲不深就讲 store 拓扑、rAF 合帧和重连策略，具体行数量级提一句即可。

## Q23 StreamEvent 三端同步契约
- Q23.1 为什么复制类型文件而不是用 npm workspace 共享？proactive 模式下为什么只放行三种生命周期状态？
- 答：要解决三个独立构建的 TS 子项目对事件定义漂移、运行时才发现不一致的问题。实现是以 shared/stream-event.ts 为唯一可编辑真源，构建步骤机械复制到 Runner/后端/Web 三端并在文件头警告禁止改副本；24 种事件类型平铺信封携带 turnId/queryRunId/agentScope/displayLevel 关联字段。同步靠四道防线：sync-stream-event.sh 内容比对才复制、typecheck diff 校验、mtime 探测事前自愈、CI `git diff --exit-code` 断言已提交副本本就一致。不用 npm workspace 的原因是容器内 Runner 有独立 package.json，无法依赖宿主的模块解析。迟到事件由 RunStreamFence 过期查询围栏丢弃——A 尝试取消后迟到的输出不得污染 B 尝试的画面。context_audit 三端一致截留服务端，防主机路径与 Prompt 装配细节泄给浏览器；proactive 模式下只放行三种生命周期状态，模型思绪视为隐私。局限是机械复制依赖 CI 纪律；扩展方向是事件类型的版本化协商。
- 降级与误区：不能说"复制过去就行了"——没有四道防线，副本漂移只会安静地等到生产环境才爆炸；讲不深就讲单一真源、复制原因和围栏丢弃的目的，24 种事件类型不逐一背。

## Q24 Electron 受限 Shell
- Q24.1 桌面壳的本质为什么是"受控浏览器"？契约测试测的是什么？
- 答：要解决渲染内容来自远端 URL 时被攻陷页面触及宿主机能力的风险。实现是薄壳桌面端：Main 进程 324 行+Preload 28 行，contextIsolation/nodeIntegration:false/sandbox:true 三项基石配置；contextBridge 只暴露 miniclawDesktop 五方法具名通道，需结果的走 invoke、发完即忘的走 send——枚举式暴露与能力透传的区别就在于攻陷页面能调用的面被钉死在五个具名方法。三层导航拦截网：setWindowOpenHandler 无条件 deny、will-navigate origin 白名单、shell.openExternal 协议白名单（http/https/mailto）。契约测试把"窄桥"原则固化为文本断言——它测的不是运行时行为，而是架构决策本身：断言 Preload 源码不得出现 fs 与 child_process 字样，防止重构时顺手删掉 sandbox:true 而 CI 无感。常规 Web 前端从不调用该桥也无需 isElectron 分支，前端保持环境无关。局限是壳的功能扩展需要同步扩契约测试；扩展方向是更多导航事件的拦截覆盖。
- 降级与误区：不能以为桌面端"就是套了个壳没做什么"——安全边界全部在 Main/Preload 的最小暴露面上；讲不深就讲三项基石配置、五方法窄桥和契约测试的动机，不逐条背拦截网参数。

## Q25 工程化验证体系与三端类型同步
- Q25.1 契约测试和单元测试的本质区别是什么？为什么 data/ 目录必须显式排除？
- 答：要解决三端独立构建导致的协议漂移与回归不可信问题。实现是统一 Vitest 单实例验证体系：一个根级配置统管后端/前端组件/Agent Runner 三端约 2500 个用例（口径注明：W27 页称 328 文件约 2500 用例，另有 W3 页约 400 个测试文件、W6 页 329 的口径，引用时注明出处页）；mkdtempSync 临时目录+vi.mock 后动态导入保证零环境污染；readonly SQLite 探针连接实现"写走被测代码、读走独立连接"；26 个 *-contract.test.ts 把源码当文本断言，形成可执行的架构决策记录——它与单元测试的本质区别在于断言对象是源码形态（如 Preload 不得含 fs 字样）而非运行时行为。make typecheck 四合一门禁（三端 tsc+StreamEvent 同步+Prompt 引用+文档链接）与 CI 七道闸门（format→sync-types git diff 终审→typecheck→vitest→build→Playwright Pixel 7 移动端 E2E→Runner 事故回放自检）共同把运行时错误提前到开发时。data/ 必须显式排除是因为 Vitest 不遵守 .gitignore，嵌套的用户项目会被误扫。事故回放自检验证"后台任务看似完结实则未完成"的历史序列会强制续写触发——把真实事故固化为回归。局限是文本断言对无害格式变化敏感；扩展方向是契约断言的 AST 化。
- 降级与误区：不能把测试数量当成单一权威数字——存在多种口径，引用必须注明出处页；讲不深就讲单实例 Vitest、契约测试的本质和 CI 七道闸门的骨架，数字只报口径并注明出处。

## Q26 配置优先级分层解析
- Q26.1 为什么系统设置"文件压过环境变量"，会话密钥却是"环境变量压过文件"？
- 答：要解决同一配置项散落在环境变量、持久化文件与代码默认值导致排障困难的问题。实现是四层配置体系：第〇层 process.loadEnvFile 最早加载并注入 undici 代理 dispatcher（import 顺序即语义）；第一层 config.ts 启动常量 import 时求值一次；第二层 runtime-config 系统设置文件整体压过环境变量——env 只是首次部署引导；第三层工作区覆盖必经 buildContainerEnvLines 四道安全过滤：ENV_KEY_RE 键名合法性、DANGEROUS_ENV_VARS 拦 LD_PRELOAD/NODE_OPTIONS/PATH、RESERVED 键平台托管、MINICLAW_CLAUDE_ENDPOINT_KIND 权威标记不可伪造。两个相反特例各有理由：系统设置"文件>环境变量"是因为文件代表管理员在 Web 界面的最新意志；会话密钥"环境变量>文件"是因为它是纯运维资产、没有 Web 界面，env 是唯一注入通道。数值归一化钳制连 env 来源也不例外，杜绝非法值穿透；第三方中转 BaseURL 下 OAuth 凭据强制剥离，防凭据发给非官方端点。设计结果是确定性行为："启动常量看环境变量、运行时设置看文件、工作区覆盖永远过不了安全闸"。局限是四层叠加的排障需要工具支持；扩展方向是配置来源的审计输出。
- 降级与误区：不能以为优先级是统一的"env 最高"——两层方向相反且都有明确的设计理由；讲不深就讲四层结构与两个特例的理由，四道过滤的名字能举出 LD_PRELOAD/NODE_OPTIONS 例子即可。

## Q27 备份恢复与日常运维
- Q27.1 为什么说硬链接会造成"打包成功但恢复必败"？恢复锁为什么宁可 fail-closed 也不自动接管？
- 答：要解决自托管系统隐性故障——备份看着成功、真正恢复时才发现必败。实现是围绕 `data/` 目录的三层目录模型（持久/瞬态/可再生）：make backup 七步流水线——硬链接 nlink>1 即拒绝（tar 会把硬链接存成 link 型条目，恢复端无条件拒绝 link 条目，于是归档里缺了真正的数据，这就是"打包成功恢复必败"的机理）；better-sqlite3 在线快照穿透 WAL 不停服（直接 cp 主库会漏掉 WAL 里已提交的事务）；符号链接三级处置；manifest v2 清单契约把"备份时不存在的组件"标记为应删除，换取恢复后状态与备份时刻严格一致；tar 原子落盘 chmod 600。make restore 纵深防御：归档条目类型白名单拒绝绝对路径与 .. 段、integrity_check 校验、带回滚的逐组件 rename 换装、陈旧互斥锁永不自动回收 fail-closed——自动接管陈旧锁可能在另一个备份进程仍在写时撕开半成品状态。整个管线由 13 个安全不变量契约测试驱动真实进程验证，强保证每一个归档都可成功恢复。局限是 nlink 检查要求备份期间避免产生硬链接的操作；扩展方向是异地归档的校验链。
- 降级与误区：不能以为"tar 打包成功=备份成功"——可恢复性是被测试钉死的契约，不是打包行为的副产品；讲不深就讲三层目录模型、在线快照与 cp 主库的区别和 fail-closed 恢复锁的理由，七步流水线不逐步背诵。

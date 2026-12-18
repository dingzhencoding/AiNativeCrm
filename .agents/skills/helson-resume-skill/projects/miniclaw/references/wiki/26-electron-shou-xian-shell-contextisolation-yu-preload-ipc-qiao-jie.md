本页剖析 Miniclaw 桌面壳的安全架构：为什么它选择"薄壳"而非传统 Electron 应用形态；`contextIsolation`、`nodeIntegration`、`sandbox` 三重隔离如何配合；Preload 层如何用 28 行代码构造一条窄 IPC 桥；以及主进程如何通过导航拦截与输入校验形成纵深防御。阅读本文需要基本的 Electron 进程模型概念（Main / Renderer 分离）。

## 架构定位：薄壳而非桌面应用

Miniclaw 的 Electron 壳与传统"桌面应用"有本质区别——全部业务逻辑（消息编排、Agent 执行、渠道适配）都运行在独立的 Backend 进程中，Web 前端由 Backend 通过 HTTP 提供，Electron 只负责三件事：提供原生窗口容器、把外部链接转交系统浏览器、提供少量系统集成（菜单与关于对话框）。这一定位直接体现在代码体量上：主进程仅 324 行，Preload 仅 28 行。

另一个关键决策是**渲染进程加载远端 URL 而非本地打包文件**。默认服务地址为 `http://127.0.0.1:3000`，可通过 CLI 参数 `--server-url` / `--renderer-url` 或环境变量 `MINICLAWS_SERVER_URL` / `MINICLAW_RENDERER_URL` 覆盖。这意味着桌面壳本质上是一个"受控浏览器"，其安全模型必须回答的问题是：当渲染进程加载的内容来自网络时，如何保证被攻陷的页面无法触及宿主机能力。

```mermaid
flowchart LR
    subgraph SHELL["Electron 桌面壳（三个信任层级）"]
        direction TB
        MAIN["🟢 Main 进程 · main.cjs<br/>Node.js 特权环境<br/>fs / shell / dialog / Menu"]
        PRELOAD["🟡 Preload · preload.cjs<br/>沙箱内隔离上下文<br/>仅暴露 5 个方法"]
        RENDERER["🔴 Renderer<br/>加载远端 Web UI<br/>无 Node 能力"]
        RENDERER -- "window.miniclawDesktop.*<br/>（contextBridge 只读代理）" --> PRELOAD
        PRELOAD -- "ipcRenderer.invoke / send<br/>5 条具名通道" --> MAIN
    end

    SERVER["Miniclaw Backend<br/>http://127.0.0.1:3000"]
    BROWSER["系统默认浏览器"]

    RENDERER -. "HTTP(S) 加载页面与 API" .-> SERVER
    MAIN -- "shell.openExternal()<br/>协议白名单校验后" --> BROWSER
```

图中颜色代表信任梯度：绿色拥有完整 Node 特权，红色（渲染进程）被视为潜在敌对环境，黄色是两者之间唯一的合法通道。这条单向收窄的通信路径正是本页标题中"受限 Shell"的含义。

Sources: [index.ts](electron/src/main/index.ts#L13-L20)、[index.ts](electron/src/main/index.ts#L69-L83)、[package.json](electron/package.json#L1-L11)

## 三重隔离：webPreferences 安全配置解析

窗口创建时的 `webPreferences` 是整个安全模型的基石，四项配置共同决定了渲染进程的能力上限：

```ts
webPreferences: {
  preload: path.join(__dirname, '..', 'dist', 'preload.cjs'),
  contextIsolation: true,
  nodeIntegration: false,
  sandbox: true,
  devTools: !app.isPackaged,
},
```

每一项都针对一类具体攻击面，缺一不可：

| 配置项 | 取值 | 防御的攻击场景 | 关闭后的后果 |
| --- | --- | --- | --- |
| `contextIsolation` | `true` | 页面脚本篡改桥接对象原型（如覆写 `Promise.then` 劫持 IPC 返回值） | 恶意页面可污染 Preload 世界，伪造或窃取 IPC 流量 |
| `nodeIntegration` | `false` | 页面直接 `require('fs')`、`require('child_process')` | 渲染进程获得完整 Node API，等同于远程代码执行 |
| `sandbox` | `true` | 即使前两层失效，渲染进程仍被限制在 OS 级沙箱内，无法自由访问文件系统与网络 | Chromium 沙箱保护消失，漏洞利用成本大幅降低 |
| `devTools` | `!app.isPackaged` | 生产构建中用户打开控制台执行任意脚本 | 打包版可被任意调试注入 |

值得注意的一个工程细节：`preload` 指向的是 `dist/preload.cjs`——TypeScript 源码经 esbuild 打包为 CommonJS 产物后才被加载（构建链路见后文）。由于开启了 `sandbox: true`，Preload 内只能使用 `electron` 的受限子集（`contextBridge`、`ipcRenderer`），无法使用任意 Node 模块，这与下文契约测试中"Preload 不得引用 `fs`"的断言互为印证。

Sources: [index.ts](electron/src/main/index.ts#L208-L214)、[tsconfig.json](electron/tsconfig.json#L1-L16)

## Preload 桥接：五方法的窄接口设计

Preload 文件完整实现不足 30 行，却浓缩了整条桥接协议的设计哲学——**枚举式暴露，而非能力透传**。它先定义一个纯数据对象，再通过 `contextBridge.exposeInMainWorld('miniclawDesktop', api)` 把该对象以只读代理的形式挂到页面全局：

| 桥接方法 | IPC 通道 | 通信模式 | 用途 |
| --- | --- | --- | --- |
| `getConfig()` | `desktop:get-config` | `invoke`（请求-响应） | 获取应用名、版本、serverUrl 等启动配置 |
| `openExternal(url)` | `desktop:open-external` | `invoke`（请求-响应） | 请求在系统浏览器打开外部链接 |
| `retry()` | `desktop:retry` | `invoke`（请求-响应） | 后端连接失败后重试加载 |
| `reload()` | `desktop:reload` | `send`（单向发射） | 触发窗口刷新，无需等待返回值 |
| `showAbout()` | `desktop:show-about` | `invoke`（请求-响应） | 弹出原生"关于"对话框 |

两个模式差异是有意为之：四个需要结果确认的操作走 `ipcRenderer.invoke`（返回 Promise），而 `reload` 这类"发完即忘"的指令走 `ipcRenderer.send`，避免制造无意义的 Promise 开销。

关于消费方有一个反直觉的事实：**常规 Web 前端从不调用这个桥接**。搜索整个 `web/src` 目录找不到任何 `miniclawDesktop` 引用——前端打开外部链接统一使用 `window.open(url, '_blank')`（例如 Provider 授权跳转、Bug 报告链接），这些调用会被主进程的 `setWindowOpenHandler` 统一拦截并转交系统浏览器（详见下一节）。目前桥接的唯一消费者是主进程内置的后端离线错误页，其中重试按钮直接调用 `window.miniclawDesktop?.retry()`。

这种设计的收益在于保持 Web 前端的**环境无关性**：同一段代码在普通浏览器标签页和 Electron 窗口中行为完全一致，无需任何 `isElectron` 分支判断；而桥接保留下来，作为未来需要感知宿主环境时的预留扩展点。

Sources: [index.ts](electron/src/preload/index.ts#L1-L28)、[index.ts](electron/src/main/index.ts#L180)、[ProviderEditor.tsx](web/src/components/settings/ProviderEditor.tsx#L269)

## 主进程纵深防御：导航拦截与输入校验

仅有窄桥还不够——渲染进程中加载的是网络内容，页面里的 `<a href>` 和 `window.open` 天然会尝试产生新导航。主进程为此布下了三层拦截网，外加 IPC 处理器自身的参数校验：

```mermaid
flowchart TD
    A["页面触发 window.open / 链接点击"] --> B{事件类型?}
    B -- "window.open" --> C["setWindowOpenHandler<br/>一律 return { action: 'deny' }"]
    B -- will-navigate --> D{目标 origin ∈ 白名单?<br/>serverUrl / rendererUrl}
    D -- 否 --> E["preventDefault() 阻断站内导航"]
    D -- 是 --> F["窗口内正常导航"]
    C --> G
    E --> G["openExternalUrl(url) 统一入口"]
    G --> H{URL 解析成功 且<br/>协议 ∈ http/https/mailto?}
    H -- 是 --> I["shell.openExternal()<br/>交由系统浏览器"]
    H -- 否 --> J["抛错拒绝 + 记录日志"]
```

第一层针对弹窗：`setWindowOpenHandler` 对所有 `window.open` 调用无条件返回 `{ action: 'deny' }`，禁止渲染进程产生任何新窗口，同时把目标 URL 送入统一的外链处理函数。第二层针对站内导航：`will-navigate` 事件中通过 `isAllowedRendererUrl` 校验目标 origin 是否属于 `serverUrl` / `rendererUrl` 白名单集合，不在名单内的导航被 `preventDefault()` 阻断并转为外部打开——这防止了被攻陷页面将窗口导航到钓鱼站点。第三层在 `openExternalUrl` 内部完成：先 `new URL()` 解析确保格式合法，再用协议白名单限定 `http:` / `https:` / `mailto:` 三种 scheme，杜绝 `file:`、`javascript:` 等危险协议借道 `shell.openExternal`。

防御不止于入口，还延伸到 IPC 处理器内部。即便某个未来版本的 Preload 出现缺陷，主进程侧的 `registerIpcHandlers` 依然独立校验每个请求：`desktop:open-external` 收到参数后先断言 `typeof url === 'string'` 再委托处理，而不是盲目信任桥接层已完成的验证。此外，启动阶段对所有来源 URL 执行的 `normalizeHttpUrl` 会拒绝包含用户名密码的 URL 并剥除 hash 片段，从配置层面消除凭证泄漏向量。

Sources: [index.ts](electron/src/main/index.ts#L217-L226)、[index.ts](electron/src/main/index.ts#L139-L147)、[index.ts](electron/src/main/index.ts#L149-L161)、[index.ts](electron/src/main/index.ts#L248-L257)、[index.ts](electron/src/main/index.ts#L50-L67)

## 契约测试：让安全配置不可回退

安全配置最大的敌人是时间——某次重构顺手删掉一行 `sandbox: true`，CI 不会报错，问题会在几个月后被安全审计发现。Miniclaw 用一个源码文本契约测试把这堵住：`tests/electron-shell-contract.test.ts` 直接读取主进程与 Preload 的 TypeScript 源文件字符串，断言关键安全语句的存在性。

第一个测试同时检查正向与负向条件：正向要求主进程源码包含 `contextIsolation: true`、`nodeIntegration: false`、`sandbox: true` 以及 `ipcMain.handle('desktop:open-external'` 通道注册；负向要求 Preload 源码**不得出现** `fs` 与 `child_process` 字样——这条负向断言把"窄桥"原则本身变成了可执行的规约，任何人往 Preload 中引入 Node 能力都会导致测试失败。第二个测试则锁定打包形态：`productName`、双平台图标路径、asar 内的文件清单以及 `extraMetadata` 注入项都必须原样存在。

这是典型的**契约测试**用法——不测运行时行为，而是把架构决策固化为文本断言。它与仓库中其他契约测试（如 Makefile 运行时契约、Docker 发布工作流契约）属于同一模式族，相关组织方式可在测试体系一节进一步了解。

Sources: [electron-shell-contract.test.ts](tests/electron-shell-contract.test.ts#L14-L24)、[electron-shell-contract.test.ts](tests/electron-shell-contract.test.ts#L26-L35)

## 构建与打包：esbuild 到 electron-builder 的两段流水线

桌面壳的构建刻意保持了极简的两段式结构：先用 esbuild 把两份 TypeScript 入口各自打包成 CommonJS 单文件产物（`--external:electron` 保证 Electron 运行时模块不被打进 bundle），再用 electron-builder 将产物连同图标资产装入 asar 归档。

| npm script | 作用 | 关键细节 |
| --- | --- | --- |
| `desktop:build:main` | 打包主进程 → `dist/main.cjs` | `--platform=node --format=cjs`，带 sourcemap |
| `desktop:build:preload` | 打包 Preload → `dist/preload.cjs` | 同上；产物即 `webPreferences.preload` 的加载目标 |
| `desktop:build` | 串行执行以上两步 | — |
| `desktop:typecheck` | 对 electron 子项目做独立类型检查 | 使用专属 tsconfig，`types: ["node", "electron"]` |
| `desktop:dev` | 构建 + 以源码目录方式启动 Electron | 开发迭代入口 |
| `desktop:package` | 构建 Web 前端 + 桌面壳 + 完整发行包 | 产出 dmg / nsis / AppImage |
| `desktop:package:dir` | 同上但仅输出未打安装包的目录 | 本地快速验证打包结果 |

打包配置中有几处值得注意的对齐关系：根 `package.json` 的 `electron` 版本（39.8.10）与 `electron-builder.yml` 顶部的 `electronVersion` 必须一致，否则下载的二进制可能与依赖树不匹配；`extraMetadata.main: dist/main.cjs` 在打包时改写 package.json 的入口字段，使其指向 asar 内的实际产物；`files` 清单只收录 `dist/**/*`、`assets/**/*` 与 `package.json` 并排除 sourcemap，压缩攻击面同时也控制包体积；`asar: true` 则防止用户篡改应用内的脚本文件。

Sources: [package.json](package.json#L25-L31)、[electron-builder.yml](electron/electron-builder.yml#L1-L36)、[tsconfig.json](electron/tsconfig.json#L1-L16)

## 运行时行为细节：单实例、状态持久化与降级页面

除安全主线外，主进程还处理了几类桌面应用的经典生命周期问题，实现方式同样体现"最小特权"思路。

**窗口状态持久化**采用手写的 JSON 方案而非引入状态库：位置尺寸写入 Electron 标准 `userData` 目录下的 `window-state.json`，写入时显式指定 `mode: 0o600` 限制文件权限；读取时逐字段用 `isFinitePositive` 校验数值有效性，损坏或缺失的字段自动回落到默认尺寸（1440×920，最小 960×640），不会因脏数据崩溃。

**单实例锁**通过 `app.requestSingleInstanceLock()` 实现：第二个实例启动时会立即退出，同时首个实例收到 `second-instance` 事件，恢复最小化窗口并聚焦——避免多窗口导致的会话混乱。

**后端离线降级**是最能体现桥接价值的一环：`loadRenderer` 加载失败时，窗口转向一个内联的 `data:text/html` 错误页，页面中的"重试连接"按钮调用 `window.miniclawDesktop?.retry()` 经桥接触发主进程重新加载。注意错误页对失败 URL 做了防注入处理——先 `JSON.stringify` 再把 `<` 替换为 Unicode 转义，确保攻击者构造的恶意 URL 无法逃逸出属性上下文执行脚本。即便在这个临时的最小页面里，XSS 防护也没有松懈。

Sources: [index.ts](electron/src/main/index.ts#L118-L137)、[index.ts](electron/src/main/index.ts#L291-L298)、[index.ts](electron/src/main/index.ts#L175-L193)

## 小结与延伸阅读

Miniclaw 的 Electron 壳展示了一种克制的设计取向：特权集中在 324 行的主进程里，Preload 只暴露五个具名方法，Web 前端完全不知道自己在桌面环境中运行，而契约测试把这套边界变成随 CI 强制执行的规约。"壳越薄、面越小"的原则贯穿始终——这也意味着桌面壳的演进空间主要在桥接方法的谨慎扩充上，而非能力的放开。

若想继续深入相关领域，推荐以下路线：

- 了解渲染进程所加载内容的来龙去脉 → [整体架构：Backend、Pi Runner、Workspace 与客户端的边界划分](4-zheng-ti-jia-gou-backend-pi-runner-workspace-yu-ke-hu-duan-de-bian-jie-hua-fen)
- 深入 Web 前端本身的架构 → [Web 前端架构：React 19、Zustand 状态管理与页面路由](24-web-qian-duan-jia-gou-react-19-zustand-zhuang-tai-guan-li-yu-ye-mian-lu-you)
- 理解前后端共享的流式数据契约 → [StreamEvent 流式契约：三端共享类型与同步机制](25-streamevent-liu-shi-qi-yue-san-duan-gong-xiang-lei-xing-yu-tong-bu-ji-zhi)
- 查看契约测试在整个测试体系中的位置 → [测试体系：单元测试、契约测试与 E2E 场景的组织方式](27-ce-shi-ti-xi-dan-yuan-ce-shi-qi-yue-ce-shi-yu-e2e-chang-jing-de-zu-zhi-fang-shi)
# WorkBuddy 本地验收记录（2026-12-16）

## 交付与复验

在已经准备好开发依赖的 test 分支运行下列命令。最后一条要求输出路径尚不存在，避免覆盖已有安装包。

```sh
pnpm build:sidebar
pnpm verify:codex-catalog
pnpm verify:codex-marketplace
pnpm test
python scripts/build-host-bundle.py release/local-check.zip
```

外层 ZIP 仅作分发。解压后，DeepSeek Harness 使用 DeepSeek-Harness.tgz。Codex 与 WorkBuddy 使用 MCP.zip 中的同一套服务和视图。Codex 沿用原清单和启动入口，WorkBuddy 通过自定义连接器调用 scripts/run-workbuddy.mjs。不要将外层包或 Harness 包直接导入 WorkBuddy。依赖准备及本地配置见 [README](../README.md#workbuddy-desktop本地自定义连接器)。

本地安装验收从解压后的外层目录选取对应文件。将以下路径换为实际解压目录。

```sh
python scripts/smoke-codex-package.py /path/to/MCP.zip
node scripts/smoke-packed-install.mjs /path/to/DeepSeek-Harness.tgz
node scripts/smoke-dsh-profile.mjs /path/to/DeepSeek-Harness.tgz
```

第一项覆盖 Codex 图表和纯文本两种模式、WorkBuddy 配置生成、两种能力目录和资源发现。它不会登录真实客户端。后两项分别验证干净运行环境和隔离的 DSH Web 宿主。DSH 共享自选仍由 Harness 单独控制。

## 真实桌面检查

macOS、WorkBuddy 5.13.1、Node.js 25.2.1、Python 3.13。只使用公开标的和基础行情，未提供私有行情 Key。该版本桌面对话声明了 MCP Apps MIME 类型，发现 23 个工具。内置 CodeBuddy 2.185.0 的命令行连接探测未声明该类型，仅发现 10 个工具。不能用命令行结果判断桌面端是否支持交互。

1. 在新任务中指定使用 superkline，打开 600519 的 60 根日线。核对日期、来源、当前价格和指标。点击标题栏箭头，聚焦时导航、时间栏和行情摘要收起，还原后重新出现。点击「右侧栏」打开原生面板。检查右侧标的、K 线数量、版本及绘图历史。
2. 在同一任务内先读当前图表，使用明确给定的价格 1500 创建一条水平线。直接价位不带候选参数。只提交一次，查询状态并等待界面回执。本轮第一次查询得到 rendered。使用最新版本及返回的历史引用撤销。撤销第一次查询为 not_reported，第二次为 rendered，最后对象数为 0。上述回执表示应用确认渲染，未做像素比对。
3. 仅在当前版本提交编辑。过期版本的准备请求应返回 chart_context_revision_conflict。切换任务后曾遇到旧会话不可用，此时需重新打开图表并核对现状。禁止自动重发变更。
4. 以 600519、600519、INVALID!!!、600000 为输入，使用紧凑模式、单并发、每页 1 条，读取 results 的 offset 1、limit 2。桌面基线与最终解压包协议复验均得到 2 成功、1 失败、1 重复，错误为 symbol_not_found，chart_changed 为 false。

## 原生右侧栏双向复验

在 macOS 的 WorkBuddy 5.13.1 中另开任务，使用本地源码连接器打开贵州茅台（600519）的 60 根日线（2026-09-16 至 2026-12-16）。点击图表标题栏的「右侧栏」，宿主按钮由「打开右侧面板」变为「收起右侧面板」，右侧选中 superkline/ft_kline_app_action 标签。左侧仍能对话，右侧保留同一标的和数据，无需重新分析。

| 操作 | 右侧图表 | 左侧核对 |
| --- | --- | --- |
| 打开面板 | 版本 1，无绘图 | 原任务可继续输入 |
| 左侧要求在 1500 元画水平线 RIGHT | 版本 2，1500，可撤销 RIGHT | 收到 rendered |
| 左侧要求把同一条线移到 1518 元 | 版本 3，1518，仍只有一条线 | 首次等待 5 秒得到 not_reported，随后只读复查得到 rendered，未再次写入 |
| 右侧点击撤销 | 版本 4，1500，可重做 RIGHT | get_chart_context 读取到版本 4，唯一对象的标识不变，价格回到 1500 |

[WorkBuddy 右侧边栏说明](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Right-Sidebar)介绍了面板功能。本次用到的 `_meta.workbuddy.ui.launchSurface` 是在该版本客户端核实的宿主专用字段，后续版本仍需复验。标题栏箭头用于卡片内聚焦，原生面板使用单独的「右侧栏」按钮。

## 验收边界

WorkBuddy 的显示模式由宿主决定。切换任务后恢复历史、所有绘图类型、其他操作系统和市场安装尚未覆盖。若宿主仍保留旧工具目录，更新目录后重新连接并新建任务。状态查询只读，不能根据服务端提交成功推断 UI 成功。本地测试不代表市场、npm 或 GitHub 已发布。

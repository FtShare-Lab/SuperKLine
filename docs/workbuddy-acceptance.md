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

1. 在新任务中指定使用 superkline，打开 600519 的 60 根日线。核对日期、来源、当前价格和指标。点击标题栏箭头，聚焦时导航、时间栏和行情摘要收起，还原后重新出现。宿主没有将图表移到右侧面板。
2. 在同一任务内先读当前图表，使用明确给定的价格 1500 创建一条水平线。直接价位不带候选参数。只提交一次，查询状态并等待界面回执。本轮第一次查询得到 rendered。使用最新版本及返回的历史引用撤销。撤销第一次查询为 not_reported，第二次为 rendered，最后对象数为 0。上述回执表示应用确认渲染，未做像素比对。
3. 仅在当前版本提交编辑。过期版本的准备请求应返回 chart_context_revision_conflict。切换任务后曾遇到旧会话不可用，此时需重新打开图表并核对现状。禁止自动重发变更。
4. 以 600519、600519、INVALID!!!、600000 为输入，使用紧凑模式、单并发、每页 1 条，读取 results 的 offset 1、limit 2。桌面基线与最终解压包协议复验均得到 2 成功、1 失败、1 重复，错误为 symbol_not_found，chart_changed 为 false。

## 验收边界

WorkBuddy 的显示模式由宿主决定。原生侧栏、切换任务后恢复历史、所有绘图类型、其他操作系统和市场安装尚未覆盖。若宿主仍保留旧工具目录，更新目录后重新连接并新建任务。状态查询只读，不能根据服务端提交成功推断 UI 成功。本地测试不代表市场、npm 或 GitHub 已发布。

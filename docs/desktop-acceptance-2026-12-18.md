# 三宿主固定候选包桌面验收

2026-12-18 · macOS Apple Silicon · 候选提交 `95ac4137cb22ab42f85e0b84234f37ce2d70d582`。三套隔离配置都使用这一提交，界面版本号仍为 0.8.2。[候选提交 CI](https://github.com/FtShare-Lab/SuperKLine/actions/runs/50044796782) 12 项全部通过。

## WorkBuddy Desktop 5.13.2

- 在干净 HOME 和应用配置中登录 WorkBuddy，从套件页添加[固定提交的 GitHub ZIP 市场](https://github.com/FtShare-Lab/SuperKLine/archive/95ac4137cb22ab42f85e0b84234f37ce2d70d582.zip)，安装 `superkline@ftshare`。清除了继承的 FtShare Key 环境变量，PATH 仅含系统目录。安装后将插件清单、MCP 配置、启动脚本、图表桥接和 Logo 与固定提交副本比对，内容相同。
- WorkBuddy 使用隔离 HOME 内自带的 Node.js 22.23.4 和 Python 3.13.12 完成依赖准备。无需单独安装 Node.js 或 Python，无需输入 FtShare Key。这次仍使用同一台 Mac，验证的是宿主实际选择的运行时。
- 从关闭的右栏开始，在首个任务请求开上证指数日 K。未点箭头、右栏或「产物」。右栏自动显示东财公开源 220 根日线，范围为 2026-01-22 至 2026-12-18，聊天内图卡收成一行。首轮助手共用时 3 分 17 秒，包含依赖准备和助手等待。

[首图和折叠图卡实拍](images/desktop-acceptance-2026-12-18/workbuddy-first-chart.png)

## DeepSeek Harness Desktop 0.2.2-rc.5

- 使用官方旧版 Desktop 和 dshmarket 1.86.1，在隔离配置中通过插件页安装正式旧包 `@ftshare-lab/dsh-kline@0.7.1`。新候选包由固定提交构建，通过本机只读 npm 测试源提供。候选 TGZ 的 SHA-256 为 `e4c86c11c2fdecee9b0f9c9c409a016b77b8afb81027c6b80284de0e2a08fb40`。
- 迁移前写入两个自定义测试分组、三只自选和一个仅供离线持久化核验的合成 Key。桌面市场对旧包显示 **Migrate to new name**。点击 **Migrate and update**，看到 **Updated — restart to apply** 后重启同一隔离配置。过程中未手动卸载旧包，也未另外安装新版。
- 重启后直接依赖和启用清单均只保留 `superkline` 这个 K 线插件。自选完整记录、分组归属与顺序逐项一致，行情源配置文件 SHA-256 未变，插件仍报告已配置且已持久化。桌面侧栏实际显示恢复后的测试分组与标的。合成 Key 无真实行情权限。
- 本轮的市场迁移映射由隔离测试源提供。当天读取公开目录仍只有旧仓库条目，缺少 `previousNpm`；[上游迁移 PR](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/pull/22526) 仍开放。公开市场上线后的原条目迁移需另行验收。

[迁移确认框实拍](images/desktop-acceptance-2026-12-18/harness-migration.png) · [重启后自选实拍](images/desktop-acceptance-2026-12-18/harness-watchlist.png)

## Codex Desktop 26.1212.41730

- 在新的隔离环境运行 `codex plugin marketplace add FtShare-Lab/SuperKLine --ref 95ac4137cb22ab42f85e0b84234f37ce2d70d582` 和 `codex plugin add superkline@ftshare`。核对市场缓存检出提交和插件 MCP 清单。
- 用户在同一隔离窗口登录、开新本机对话，请求上证指数日 K，未点击展开。桌面自动打开右栏，聊天里只留 **Opened Super K-Line**。首图结果为 220 根日线，首次欢迎页仍覆盖图表主体，可以关闭后看图。此次未配 FtShare Key。

[Codex 首图实拍](images/desktop-acceptance-2026-12-18/codex-first-chart.png)

# 三宿主回归与验收

## 本地复验

在仓库根目录执行。使用项目测试环境中的 Python。发行包路径需要空目录，首次安装会下载公开依赖。用隔离配置运行宿主，不读取日常自选或个人凭据。

```sh
pnpm build:sidebar
pnpm sync:codex-marketplace
pnpm verify:codex-marketplace
pnpm verify:codex-catalog
pnpm verify:brand
pnpm verify:ftshare-links
pnpm test
out=$(mktemp -d)
python scripts/build-host-bundle.py "$out/build.zip"
unzip -q "$out/build.zip" -d "$out/dist"
node scripts/smoke-packed-install.mjs "$out/dist/DeepSeek-Harness.tgz"
node scripts/smoke-dsh-profile.mjs "$out/dist/DeepSeek-Harness.tgz"
python scripts/smoke-codex-package.py "$out/dist/MCP.zip" --workbuddy-runtime
```

默认 MCP 安装测试检查 WorkBuddy 的启动、工具发现和资源读取。加上 `--workbuddy-runtime` 后使用临时 HOME 准备 Python，并通过两个入口分别验证纯文本和 MCP Apps 协议。交互测试用独立图表准备 SMA、EMA 和 BBANDS 批量编辑，检查只读查询不会挂载空图，未收到界面回执时不能取得撤销凭据。测试客户端不发送虚构的渲染确认。

## 回归范围

| 问题 | 检查点 |
| --- | --- |
| [#51](https://github.com/FtShare-Lab/SuperKLine/issues/51) | 先看本地工具目录，再查运行状态。ChatGPT Work 的工具可见性须在该模式单独验证。 |
| [#52](https://github.com/FtShare-Lab/SuperKLine/issues/52) | 向外部指标入口传入矛盾 OHLC、负成交量和冲突时间戳。对同一股票请求 10、20、30 根不复权季线，核对来源、末日、收盘价和完整度。 |
| [#53](https://github.com/FtShare-Lab/SuperKLine/issues/53) 和 [#56](https://github.com/FtShare-Lab/SuperKLine/issues/56) | 分别验证指标引用、批量事务及九转摘要到绘图的转换。 |
| [#54](https://github.com/FtShare-Lab/SuperKLine/issues/54) | 匿名、明确拒绝、权限和限流分开验证。图表临时 Key 不进入服务级查询。WorkBuddy 的本地保存选项须保留用户选择。 |
| [#55](https://github.com/FtShare-Lab/SuperKLine/issues/55) 和 [#57](https://github.com/FtShare-Lab/SuperKLine/issues/57) | 核对状态提交、界面回执、撤销凭据和容量提示。达到 64 条后保留原引用。 |
| [#58](https://github.com/FtShare-Lab/SuperKLine/issues/58) | 核对安装包函数目录及三项补齐函数的计算输出。参见[版本与宿主](chart-functions.md)。 |
| [#59](https://github.com/FtShare-Lab/SuperKLine/issues/59) | 检查最新发布和数据源原序、不同日期分开、同日相同事件聚合及来源链接保留。 |

## 桌面复核

### 让宿主自主体验

在各宿主新建测试对话，用日常语言描述同一个需求。让宿主自己选择工具。示例：

> 帮我把紫金矿业、洛阳钼业和山东黄金近 23 个交易日放在一张图上比一比，给紫金标出关键支撑。顺便说说画线确认、设置和更新哪里不顺手。只用公开日线，限这次新任务，不改个人设置和自选，不实际升级。看不到的界面请直说。

- 记录实际安装版本、宿主选择的工具和首次反馈。分别注明桌面直接观察、模型从工具回执得出的判断、CLI 或模拟结果。AI 无法操作设置时，由测试者在桌面复核手动检查、自动检查偏好、版本与检查时间。
- 核对主图与两条同行曲线的共同基准、来源和实际日期。排名两端必须都有真实收盘价，排除失败和重复标的。主图画线后切换任务再返回，同行叠加应保留。遇到无共同区间时不得推算排名。
- 记录首次画线和继续画线各自需要几次查询，分开记录提交、渲染、可见与撤销状态。首次提交没有渲染回执时，只读等待原操作，禁止重发。收到回执也不能推断用户已看到图。

### 各端功能检查

在各自的隔离会话中打开测试股票，画趋势线、通道、均线和布林带。检查界面实际位置、对象清单与原操作回执。切换股票、任务，尝试使用旧版本提交，预期拒绝。返回原图，核对对象和锚点后修改、撤销和重做。用重复股票和一个错误代码进行分页巡检，确认当前图未改变。

WorkBuddy 另需检查默认右栏自动展开、内联折叠、失败回退、--inline 手动展开、重启后恢复已确认对象和重新取得编辑权限。Codex 检查本地会话与 Work 会话的目录差异。DeepSeek Harness 检查侧栏与本宿主自选范围。未收到界面回执时只查询原候选，不重发编辑。协议测试不能证明桌面渲染、侧栏状态或真实撤销成功。

- WorkBuddy 用官方 FtShare MCP 导入行情，画线前后分别切到无图任务再返回。记录是否自动显示原图，空白时单独验证右栏「＋」新标签页中的图表条目能否恢复。核对标的、日期、线价和撤销结果。手动恢复成功不能计为自动恢复通过。
- WorkBuddy 完全退出后重启，回到原任务，用原引用调用 `reopen_chart`。核对标的、末根日期和画线价格，确认没有重新分析。旧编辑凭据应失效，新的图表版本可以继续编辑。
- Codex 桌面在原图上用 `prepare_chart_edit` 指定水平线价格并提交一次。让图表进入可见区域，用原候选查询 `get_chart_edit_status`，确认 `rendered` 和历史凭据。撤销、重做后分别核对版本、回执和对象数量。

## 开图回执

Codex 与 WorkBuddy 的开图返回中，`ok` 表示调用成功，`chart_ready` 表示图表数据已生成。使用同一任务返回的 `context_ref` 查询 `get_chart_context`，核对股票、周期、版本与 `chart_display`。只读查询不打开新图。

- `rendered=true` 代表该版本已有图表组件完成行情及绘图检查。未收到回执时为 `null`。
- `visible=true` 代表近期检测到图表位于可见页面的视口内。无法证明屏幕未被其他窗口遮挡或用户已看过。
- `pending` 或 `pending_visibility` 时等界面挂载后再读一次。确认后查看 `surface`、`age_ms` 和 `visible`。回执超过 8 秒转为 `stale`，此时可见性未知。
- 绘图仍需核对原候选的 `ui_receipt=rendered`，禁止根据开图回执重复提交或确认编辑。

## 2026-12-17 macOS 本地记录

本次使用隔离的系统主目录与测试插件，未使用个人 FtShare Key。当前目录是开发版，安装包版本号沿用仓库值。未测试在线市场更新。

| 桌面端 | 已观察到的结果 | 验收边界 |
| --- | --- | --- |
| Codex 26.1212.41730 | 隔离探针调用 `ui/request-display-mode` 收到 `fullscreen`，操作人确认自动进入右栏。接入正式的首次挂载检查后，第二轮两根合成日线回传版本 1、`rendered=true`、`visible=null`、`surface=inline`、`age_ms=8` | 第二轮未保留原引用，无法确认稳定后的可见性。不得以第一轮的展开证明第二轮可见 |
| WorkBuddy 5.13.1 | 通过自带命令从本地市场安装，重启后工具可见。导入 3 根 TEST.X 合成日线，末收 13。右侧原生标签自动打开，左侧编辑卡折叠。水平线 Demo125 价格 12.5 有 rendered 回执，撤销和重做后版本从 3 到 5。切到无图任务未显示旧图。返回原任务后只显示标签，调用一次 reopen_chart 恢复版本 6 和原线，再撤销到版本 7 | 未证明自动重挂载每次成功。未复测趋势线、通道 |
| DeepSeek Harness 0.3.0-rc.1 | 隔离桌面安装本地 tgz 并启用原生侧栏。撤销测试授权后打开上证指数，232 根日线，2026-01-05 至 2026-12-17 | 未在登录模型下验收 AI 绘图 |

在 WorkBuddy 单独安装 Node 模拟行情插件，独立进程记录到 tools/list 和 tools/call。通过模型调用第二个服务 ft-kline 的 analyze_kline_rows。来源 synthetic-fixture，FTTEST.X 三根日线末收 25，右栏日期 2026-12-16。第一次读取 rendered=true、visible=null，稍后同图 get_chart_context 返回 fullscreen、rendered=true、visible=true、age_ms=2204。最终代码把仍等待视口回执的状态细分为 pending_visibility。真实 FtShare MCP 未连接，未验证真实账户数据、权限和图内刷新。

使用随机测试值在 Harness 桌面确认发现、授权引用 Codex 配置、重启后保留、撤销、重新授权和再次撤销。修复了对 structuredContent 包装的误判。WorkBuddy 桌面确认发现、授权引用 Harness 插件保存的配置和撤销。六个方向的自动化使用隔离目录，覆盖来源更新、当前宿主优先及撤销后保留来源。

耗时对照使用预装依赖、本地 stdio、两根合成日线和 compact=true。Codex 入口从起进程到第一次返回 1820 毫秒，随后 10 次中位数 1.24 毫秒。WorkBuddy 入口关闭快照后同样测得 2251 毫秒与 1.22 毫秒。只用于区分服务启动和计算开销，不含模型调度、首次下载、网络行情及界面渲染。

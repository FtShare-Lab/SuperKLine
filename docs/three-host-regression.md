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

在各自的隔离会话中打开测试股票，画趋势线、通道、均线和布林带。检查界面实际位置、对象清单与原操作回执。切换股票、任务，尝试使用旧版本提交，预期拒绝。返回原图，核对对象和锚点后修改、撤销和重做。用重复股票和一个错误代码进行分页巡检，确认当前图未改变。

WorkBuddy 另需检查右栏自动展开、内联折叠、重启后恢复已确认对象和重新取得编辑权限。Codex 检查本地会话与 Work 会话的目录差异。DeepSeek Harness 检查侧栏与本宿主自选范围。未收到界面回执时只查询原候选，不重发编辑。协议测试不能证明桌面渲染、侧栏状态或真实撤销成功。

- WorkBuddy 完全退出后重启，回到原任务，用原引用调用 `reopen_chart`。核对标的、末根日期和画线价格，确认没有重新分析。旧编辑凭据应失效，新的图表版本可以继续编辑。
- Codex 桌面在原图上用 `prepare_chart_edit` 指定水平线价格并提交一次。让图表进入可见区域，用原候选查询 `get_chart_edit_status`，确认 `rendered` 和历史凭据。撤销、重做后分别核对版本、回执和对象数量。

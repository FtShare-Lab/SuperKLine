# 超级K线助手 · Super K-Line

免费行情数据。在 FtAi Desktop 右栏看 K 线、对比股票，让 AI 画线、撤销和重做。免费覆盖依公开源与账号权限而定。

## 打开第一张图

在对话标题栏点击 K 线图标，或输入 `/kline` 打开上证指数日 K。也可以直接说「用超级K线助手打开贵州茅台日 K，在最新收盘价画一条水平线」。

在图表顶部搜索股票或指数。输入 `/kline-line` 标出最新收盘价，用 `/kline-undo` 和 `/kline-redo` 撤销或重做。快捷命令无需模型额度，行情查询仍可能消耗 FtShare 额度。

个股图表的「K线形态」在「绘图」旁边。点击后按当前股票和快照日期查询 FtShare 形态标注，点击「查看形态」可在 15 分钟图上核对区间和已提供的关键点。此接口列在 FtShare 进阶版，实际可用性取决于当前账号权限。

在 FtAi 标题栏点击「隐藏标签页」可收起右栏。

画线回执中的 `iso` 使用 UTC（`isoTimeZone="UTC"`），`timeZone` 是交易所时区。日 K 保留行情源提供的时间戳，各市场的日 K 时间可能对应交易日期零点或收盘时间。

`inspect` 的 `latestTruncated` 和兼容字段 `truncated` 都表示最近画线摘要有省略。需查全量时从 `offset=0` 读取 `items`，按 `nextOffset` 继续，直到其值为 `null`。

## 数据与权限

向 FtShare 官方网关取数时默认附带产品和宿主渠道标签。可设置 `SUPERKLINE_GATEWAY_UTM=0` 并重启宿主关闭。使用统计默认开启。有接收端时自动发送按宿主和日期汇总的功能次数、接口档位与回访标记，保留 30 天。宿主环境变量 `SUPERKLINE_METRICS` 设为 `local` 可仅在本机累计，设为 `off` 可关闭，重启宿主生效。

- 插件通过 `ftshare.token` 使用当前 FtAi 账号的 FtShare 订阅。可以仅允许本次，无需另填 Key。也可在设置中单独登录或配置 API Key。
- 行情查询会把证券代码、周期等查询条件发送给 FtShare 或所选数据源。可用范围和延迟以数据源为准。
- 本机 Python 服务处理行情与图表请求。宿主授权令牌不会写入插件配置。插件本地配置与缓存位于 `~/.config/superkline-ftai/profile`，另行登录和手动保存的凭据请在卸载前从设置中清除。桌面本地缓存可在原对话恢复最近一张图和已确认的画线。缓存行情可能过时，请刷新核对。清理缓存可能丢失画线，请自行留存重要标注。
- 首次开图自动检测可用的 Python 3.11+ 环境。若缺少依赖，可在右栏指定已有解释器，或选择创建专用环境并联网安装依赖，已在 macOS 的 FtAi Desktop 0.16.7 测试。

[使用反馈](https://github.com/FtShare-Lab/SuperKLine/issues)

## English

Free market data for interactive charts in FtAi Desktop. Free coverage depends on public sources and account access. Click the chart icon in the conversation header or type `/kline`. Ask Super K-Line to open a daily chart and draw a line, then use `/kline-undo` or `/kline-redo`.

Official FtShare requests include channel tags by default. Set `SUPERKLINE_GATEWAY_UTM=0` and restart the host to disable them. Usage counting is enabled by default. In Settings, choose local-only counting or turn it off.

The plugin uses `ftshare.token` for your FtShare subscription. Quotes may use your allowance. Query parameters go to the selected provider. The local Python service does not persist the host token. Clear separately saved credentials before uninstalling. The first chart checks existing Python 3.11+ environments. If dependencies are missing, select an interpreter or create a dedicated environment in the sidebar.

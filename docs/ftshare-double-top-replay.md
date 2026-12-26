# FtShare 15 分钟形态回放

维护者可通过 DeepSeek Harness 的 `analyze_kline_rows` 将 FtShare 的 27 种形态记录逐条叠加到对应的 15 分钟行情上。`ftshare_pattern.pattern` 的枚举列出可用形态。回放绘制可验证的关键点和显式提供的水平参考线，用来核对时间、点位与窗口。普通行情分析继续使用原参数。

1. 传入带交易所后缀的 `symbol`，将 `interval` 设为 `minute`、`adjust` 设为 `none`。
2. 在 `rows` 中传入同一标的的不复权完整 15 分钟 OHLCV。每根均须带真实开盘和收盘时间，可使用 `open_time` 和 `time`，单位为 Unix 秒。
3. 将形态记录作为 `ftshare_pattern` 传入。使用 `pattern`、`stock_code`、`start_time`、`end_time` 和 `key_points`，并显式设置 `time_basis` 为 `bar_open`。时间写为北京时间的 `YYYY-MM-DD HH:MM`。将接口的 `key_levels`、`support_levels`、`resistance_levels` 原样放入形态记录。插件按价格去重，绘制淡虚线。只有用户另外要求可编辑的水平线时才使用 `horizontal_levels`，避免同一价位再次出现彩色价签。旧的 `ftshare_double_top` 和可选的 `neckline_price` 仍可用于双重顶。每次调用只选一种输入形式。

需要对照原图时，在 `ftshare_pattern` 中设置 `include_context: true` 保留全部输入 K 线，外层传 `indicators: []` 隐藏默认指标。蓝色阴影只覆盖形态范围，`shape_import.highlight` 返回首尾 K 线的收盘时间戳。蓝点定位原始价位，文字框和引线随视口布局。若有原图的水平虚线价位，可用 `guides` 显式传入最多 32 项，每项包含正数 `price` 及 `color`（`red` 或 `green`）。这是插件的可选绘图参数。请把读图估算值和 FtShare 原始字段分开记录。未提供时不会推测虚线。

图表按实际开盘时间寻找关键点对应的 K 线，再使用同一根 K 线的实际收盘时间绘制文字标注。每条标注保留自己的点位和显示名。形态起止是估算的显示范围，图表显示与范围重叠的完整 K 线，包含在 `end_time` 开盘的那根。已核对的关键点可扩展范围。只选到一根时会补一根相邻 K 线用于图表分析。回放窗口替代最近 K 线的 `limit`。相同输入生成相同的图形标识。

图表按接口给出的时间、价格和文字绘制关键点。即使价格与当根 OHLC 均不同，也按原价绘制，`shape_import.warnings` 中用从零开始的 `index` 记录该点。回执的 `anchors` 列出已定位点，`unresolved` 列出缺少对应 K 线的点。部分时间缺失时，可定位的点仍会显示，并返回 `partial`。实际显示窗口见 `shape_import.display_window`。只有 `chart_ready` 为真时才有可供宿主打开的图表快照。

重复的文字标签会保留为独立点。同一根 K 线上的多个价位也会各自标注。突破缺口可能需要形态开始前的行情，请让 `rows` 覆盖这些关键点。上轨和下轨等形态线需要上游明确给出绘图依据。正式自动接入需要确定 FtShare 的取数入口，以及用于生成形态的分钟行情和复权口径。

当 `key_points` 缺失、为 `null` 或为空数组时，导入器仍绘制与形态区间重叠的行情和阴影，在图上提示“FtShare 未提供关键点”，并返回 `partial` 和 `no_key_points`。单个有效点可单独绘制。已提供但无法定位的点列在 `unresolved` 中。区间与点位都无法对应输入行情时，导入会返回错误。

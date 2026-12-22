# FtShare 15 分钟双重顶回放

维护者可通过 DeepSeek Harness 的 `analyze_kline_rows` 将已取得的 FtShare 双重顶记录叠加到供给的 15 分钟行情上。回放用来核对时间、点位与窗口。普通行情分析继续使用原参数。

1. 传入带交易所后缀的 `symbol`，将 `interval` 设为 `minute`、`adjust` 设为 `none`。
2. 在 `rows` 中传入同一标的的不复权完整 15 分钟 OHLCV。每根均须带真实开盘和收盘时间，可使用 `open_time` 和 `time`，单位为 Unix 秒。
3. 将形态记录作为 `ftshare_double_top` 传入。使用 `pattern`、`stock_code`、`start_time`、`end_time` 和 `key_points`，并显式设置 `time_basis` 为 `bar_open`。时间写为北京时间的 `YYYY-MM-DD HH:MM`。已核实颈线价格时，可以提供 `neckline_price`。

图表按实际开盘时间寻找对应 K 线，再使用同一根的收盘时间绘制文字标注。每条标注保留自己的点位和显示名。图表首尾按形态起止和已核对的点位设置，回放窗口替代最近 K 线的 `limit`。相同输入生成相同的图形标识。

在回执中核对 `shape_import.display_window`、`anchors` 和 `unresolved`。缺少对应 K 线或点位价格与该根 OHLC 不符时，回执列明原因。至少一个点核对成功时，其余可用点仍会显示，并返回 `partial`。只有 `chart_ready` 为真时才有可供宿主打开的图表快照。

当前回放用于明确采用开盘时间口径的双重顶测试。正式自动接入需要接口方确认周期、时间和复权口径。

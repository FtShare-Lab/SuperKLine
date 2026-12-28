# Super K-Line 0.10.0

- A 股分钟图可在「自定义」中指定每根 K 线的分钟数和起止时间。例如，输入 19 分钟即可查看该区间内完整的 19 分钟 K 线。宿主工具也可指定历史窗口。
- 「K线形态」可按股票和日期查询 FtShare 识别结果，在 15 分钟图上绘制区间以及接口提供的关键点和参考价位。覆盖范围取决于账号权限和当日数据。
- 新增 FtAi Desktop 适配，复用宿主的 FtShare 授权。在空白右栏点「打开上证指数日 K」即可开始看图。
- 市场页并行加载指数和板块数据，全局刷新会更新当前页面。缩放或向左浏览历史行情时，形态标注跟随对应 K 线。
- 使用统计默认开启，配置接收端后会发送每日汇总。可通过宿主环境变量 `SUPERKLINE_METRICS` 选择仅在本机累计（`local`）或关闭（`off`），重启宿主后生效。

DeepSeek Harness Desktop 在插件页按 npm 包名 `superkline` 安装或更新。其他宿主请参阅[安装说明](https://github.com/FtShare-Lab/SuperKLine/blob/v0.10.0/README.md#安装)。

# Super K-Line 0.9.1

免费行情数据。打开日 K、对比多股、让 AI 画支撑位或趋势通道，并在同一张图上修改、撤销。免费覆盖依公开源与 FtShare 账号权限而定。

- **AI 一键安装**。从 README 复制提示词，让当前桌面 Agent 安装并打开第一张图。手动安装和环境要求见独立指南。
- **WorkBuddy Desktop** 可从 FtShare 市场安装 `superkline@ftshare`。macOS 5.13.2 已验证可使用宿主自带运行时。首图请求打开右栏，确认显示后收起对话图卡。回到原任务时可用原图快照恢复已确认的画线。
- **Codex Desktop** 的首图会请求打开右栏，宿主展开后收起内嵌图卡。市场安装保留 `superkline@ftshare`。
- **DeepSeek Harness** 继续使用 npm 包 `superkline`。修复旧日线快照与当前图的来源核对，画线、撤销和重做可在同一次调用内等待应用回执。当前回执可用于核对图表对象和几何位置。
- **更新和反馈**可在设置页查看。市场版通过宿主更新，托管独立版可校验升级包并在失败时恢复，同时可预览并复制反馈草稿。
- **主题和对比**可随宿主切换浅色或深色，也可手动选择。多股对比按共有交易日对齐。

WorkBuddy 5.13.2 的旧套件页可能仍以 `superkline` 和字母 S 显示市场卡。若宿主未打开右栏，可从原图卡展开。DeepSeek Harness 的绘图回执尚未提供桌面像素核验。沿用现有安装身份，旧包名的市场迁移取决于上游兼容入口。

[安装指引](https://github.com/FtShare-Lab/SuperKLine#readme) · [三宿主本地验收记录](https://github.com/FtShare-Lab/SuperKLine/blob/main/docs/workbuddy-acceptance.md)

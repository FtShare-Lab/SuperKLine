# FtAi Desktop 插件市场 · 本地草稿

[开放平台](https://ftai.chat/open/plugins) · [发布与安装指南](https://ftai.chat/desktop/docs/plugins/publish)

## 插件资料

- npm 包名 `@ftshare-lab/superkline-ftai`（候选，平台创建后不可修改）
- 原版仓库 [FtShare-Lab/SuperKLine](https://github.com/FtShare-Lab/SuperKLine)
- 作者 FtShare-Lab，许可证 MIT
- 中文名 **超级K线助手**
- 中文简介　免费行情数据。在右栏看 K 线、对比股票，用对话画线和撤销。免费覆盖依公开源与账号权限而定。
- 英文名 **Super K-Line**
- 英文简介　Free market data. View charts, compare stocks and draw or undo in chat. Free coverage depends on public sources and account access.
- 图标用仓库 assets/superkline-market.png 原图，512 × 512。已安装列表使用市场记录中的图标。
- 详情页使用本包 README.md。实测环境为 macOS，FtAi Desktop 0.16.7，插件契约 ^2.5.0。
- 仅声明 ftshare.token，用于按需查询行情、资讯和公司数据。用户可只允许本次。插件后端运行本机 Python，使用用户级独立目录，不持久化宿主令牌。

## 版本说明草稿

在 FtAi 对话标题栏一键打开图表，复用当前账号的 FtShare 订阅。支持多股对比、水平线、趋势线、撤销与重做。没有模型额度时也可使用快捷命令。

## 审核复现

1. 打开已有对话，点击标题栏的 K 线图标，按提示选择「仅允许本次」。检查右栏、设置中的当前宿主和连接状态。
2. 发送「用超级K线助手打开贵州茅台日 K，在最新收盘价画水平线」，确认右栏自动打开。依次撤销和重做，检查图层数量。
3. 输入 /kline 打开上证指数。用顶部搜索切换至个股，查看资讯、公司、板块和对比。覆盖取决于当前账号权限。

## 公开发布前仍需处理

- 核实 npm scope 发布权限、最终包名和正式版本。当前 0.2.5 仅用于本机验证，保留 private 防止误发。
- 本机已有 Python 环境。普通用户首次安装还要解决依赖准备，验证无 DSH 的全新机器、默认源重启和卸载清理。
- 复核双语错误提示、隐私说明、运行依赖和开源许可。上架图标使用平台表单支持的方式提供，不能将本机路径填入公开记录。
- 独立确认发布授权后才可操作。按仓库规则先合入 main，再发布 npm 公共包。网页新建插件、选择精确版本生成草稿、提交审核、等待镜像同步及审核通过，最后手动上架。首次资料和版本一起审核，后续资料变更通过即生效。

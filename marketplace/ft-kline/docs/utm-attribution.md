# 官网入口与渠道统计

图表顶部「FtShare」打开官网；欢迎页和「设置 → FtShare 配置」提供注册／登录。登录后返回 API Key 管理页（`https://ftai.chat/api-keys`）获取 Key，再粘贴到插件并测试连接。官网登录不会自动授权图表取数，本版不接入 OAuth。

## 前往 FtShare

官网与登录链接使用 `utm_source=dsh_kline`、`utm_medium=AI`；`utm_campaign` 按宿主使用 `dsh`、`codex` 或 `workbuddy`，`utm_content` 区分 `header`、`welcome`、`settings`、`help`、`market_footer`。中英文 README 使用 `readme-zh`、`readme-en`。

这些标签随链接交给官网。插件不上传 Key、行情、对话或安装记录。我们验证链接携带字段，无法从插件端独立确认 FtShare 内部是否完成注册、付费归因；本轮未登录用户账号或修改官方统计后台。

## 插件安装与下载入口

README 直接提供 DSH Desktop 安装步骤、可复制给 Agent 的安装提示，以及 Codex 安装命令。DSH 的 npm 包名为 `superkline`；Codex 插件标识为 `superkline@ftshare`。发行附件直达 GitHub Releases，包信息直达 npm。

推广链接继续使用 `utm_source=dsh_kline`。GitHub README 中的外链使用 `utm_medium=github`、`utm_campaign=evergreen`，`utm_content` 区分入口和语言；前往 FtShare 官网的链接保留前述 `AI` medium 与宿主 campaign。npm 下载量不代表独立安装人数。

## 全入口校验

K-Line 的官网、注册／登录、申请 Key、API 文档、SDK／MCP 来源说明，以及中英文 README 与指南中的官网链接统一携带 `utm_source=dsh_kline`、medium、campaign、content；登录回跳地址也保留这些标签。`verify:ftshare-links` 在构建与打包时检查当前可点击的文档和静态页面链接，测试覆盖 DSH／Codex／WorkBuddy 动态入口与来源说明。旧版本发行记录保持原样。

UTM 只附加到供人点击的官网和文档链接。行情 API 请求不加 UTM；官方旧网关通过客户端参数迁往 `https://ftai.chat/ftshare-gateway/`，自定义网关、SDK 下载地址、身份凭据和其他数据商链接保持其原有协议，不把推广参数混入取数请求。官网对注册与付费的实际归因仍须在官方后台核实。

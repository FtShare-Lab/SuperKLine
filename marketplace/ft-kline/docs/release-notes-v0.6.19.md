# v0.6.19 · FtShare 地址迁移与宿主声明

- 官网、API Key 管理和接口文档统一使用 FtShare 新地址；登录后返回 Key 管理页，动态与静态备用链接均保留 K-Line 的 UTM。
- 补上地址替换遗漏的 UTM 识别与检查逻辑，旧官网／账号页／文档链接规范化到当前入口；构建时检查旧链接和嵌套登录回跳，防止再次遗漏。
- 固定 SDK 的旧官方网关按客户端迁往新网关，自定义网关配置保持不变；请求不加推广参数，不增加跨网关重试。
- 更新 Codex 图表资源标识，避免升级后沿用旧链接缓存。
- 正式带入 `engines.dsh` 宿主要求与“免费行情数据 / Free market data”简介，补齐 Desktop 应用内安装说明；不改写既有发行版本。市场双语卡片简介仍依赖上游目录 PR 合入与刷新。

保留既有行情、指标与绘图能力、FtShare Logo 和覆盖范围说明；不增加 OAuth 或安装遥测。详见[迁移说明](https://github.com/FTShare-Lab/dsh_kline/blob/v0.6.19/docs/ftshare-url-migration.md)和[发布验收](https://github.com/FTShare-Lab/dsh_kline/blob/v0.6.19/docs/release-acceptance-v0.6.19.md)。

发布前须通过跨平台／真实宿主 CI、安装包与下载附件核对；npm 使用同一份 GitHub TGZ，并继续验证官方源和国内镜像。未执行的步骤不计作通过。

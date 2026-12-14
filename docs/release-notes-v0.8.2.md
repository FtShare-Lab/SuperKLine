# 超级K线助手 0.8.2

**DeepSeek Harness 插件可接入同一份自选，Codex 安装标识统一为 `superkline@ftshare`。**

## 本次更新

- 新增只读自选接口 `superkline.watchlist.v1`，提供分组、分页与一致快照，保留同票跨组归属和顺序。默认关闭，由本机用户开启并限制分组；接入方不需要模型中转或直接读取文件。其他插件仍需主动接入，不会更新后自动互通。
- 共享读取明确区分空列表、存储损坏、权限不足与服务未就绪；不暴露凭据，不修改自选或图表。重启使旧分页引用失效，读取期间数据变化时要求重新获取。接口面向同一宿主的受信任插件，不提供逐插件身份隔离、写入或 Codex 跨宿主同步。
- 对外品牌拼写统一为 `FtShare`，覆盖设置、欢迎页、行情来源、工具说明、插件元数据和文档；保留真实技术标识、环境变量及历史截图，增加拼写检查。
- Codex GitHub 源使用 `superkline@ftshare`，本地 ZIP 源使用 `superkline@ftshare-local`。内部 MCP、资源和运行时存储标识保持兼容。

## 怎么升级

- DeepSeek Harness Desktop：在应用内插件页更新 `superkline`，按宿主提示重启。npm 包名、自选和凭据位置不变；共享默认不开启。接入步骤见[只读共享接口](watchlist-sharing.md)。
- Codex：刷新跟踪 `main` 的源后安装 `superkline@ftshare`，停用旧 `ft-kline` 身份，避免同时启用两份。旧标签固定源需要先切换跟踪目标；新身份可能需要重新授权。完整步骤见[迁移说明](superkline-migration.md)。
- 仍使用旧 scope 包 `@ftshare-lab/dsh-kline`：本版不会让普通 npm 更新自动跨包名迁移，不要删除原配置来解决市场迁移问题。

本版共享接口通过真实 DeepSeek Harness Web 的独立消费者、重启保留和关闭后拒绝访问验收；未将其称为原生 Desktop 界面验收。Codex 共享范围仍限原有连接生命周期。详见[验收记录](release-acceptance-v0.8.2.md)。

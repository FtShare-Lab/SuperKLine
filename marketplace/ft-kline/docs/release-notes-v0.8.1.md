# 超级K线助手 0.8.1

**DSH 更新后，减少因插件版本声明造成的安装阻碍。**

DSH 更新较快，旧版 `0.8.0` 的宿主版本上限会使 DSH `0.3.0-rc.1` 拒绝安装，即使插件仍可能正常工作。`0.8.1` 移除这项版本限制，保留 Node.js／Python 要求和原有权限检查，并增加新版宿主的持续安装测试。

这不代表所有未来宿主都已验证。已完成的检查、Desktop 验收与尚未覆盖的范围见[验收记录](release-acceptance-v0.8.1.md)。

README 现在直接提供安装步骤：DSH 插件页输入 `superkline`，也可复制安装提示让 Agent 代装。Codex 的插件源与安装标识单独说明，发行附件直达 GitHub Releases。

## 怎么升级

- 已使用 `superkline@0.8.0`：在同一 DSH Desktop 的插件页检查更新，更新后按宿主提示重启，无需卸载或重新配置。安装名仍为 `superkline`。
- 仍使用 `@ftshare-lab/dsh-kline@0.7.1`：保留原安装，等待市场迁移入口上线。此补丁不会让普通 npm 更新自动跨包名迁移，详见[旧用户升级指引](superkline-migration.md)。

本次不修改自选、分组、配置或绘图的存储位置，不进行数据清理。历史绘图恢复仍遵循[原有条件](watchlist-workflows.md)。

# 0.8.1 发布前验收记录

2026-12-14，在 `test` 分支完成下述发布前验收；记录验收时尚未打 tag 或发布 npm。正式分发状态以 [GitHub Releases](https://github.com/FtShare-Lab/SuperKLine/releases) 和 [npm](https://www.npmjs.com/package/superkline) 为准。

## 改动

移除 `engines.dsh` 限制，保留 Node.js／Python 要求及运行时权限检查；CI 增加 DSH `0.3.0-rc.1` 与 Node.js `24.22.3` 组合。包名、插件标识、路由及数据位置不变。

前一轮同一运行代码通过 Node `552` 项、Python `776` 项测试（`1` 项跳过），以及真实 DSH Web `0.3.0-rc.1` 的安装、启动、自选持久化和权限验收。新候选包的打包、安装及 Desktop 检查结果见下，不将已有 Web 结果替代 Desktop 验收。

## 本轮结果

- 更新版本与生成目录后，全量测试通过：Node `552` 项，Python `776` 项通过、`1` 项跳过，另有 `372` 个子测试通过。
- 构建与 npm 包结构校验通过。Codex 初次打包发现启动目录仍带旧版本号，重新生成 Codex／DSH 工具目录并同步公开副本后，ZIP 结构验证通过。
- DSH Desktop 使用本机安装的 `0.3.0-rc.1` 应用副本、独立应用标识和临时 profile／用户目录。仅测试副本重新签名以便单独识别窗口，未修改原应用。模型仅连接本机模拟服务，无真实模型或行情凭据。
- 先在 `0.8.0` 临时兼容探测包中，通过界面创建 `QA Growth` 分组并收藏 MSFT。该探测包仅调整宿主声明；不能把这一步称为原始 npm `0.8.0` 在新宿主上的直接运行成功。
- 使用 Desktop 自带 CLI 在同一临时 profile 更新为候选 `0.8.1`，没有卸载。重启后界面显示 `Current version v 0.8.1`；已安装包无 `engines.dsh`。自选与分组状态文件、宿主 profile 配置摘要与更新前完全一致，界面能打开 `QA Growth` 并从自选加载 MSFT 日线（239 根）。本次未配置真实 Key，不据此宣称验证了真实账号权限。
- 在 A 的 MSFT 图通过绘图面板创建水平线，等待 `Drawn` 和对象清单，再操作工具栏撤销与重做，得到 `Undone`／`Redone` 回执。重做后清单只有一个对象 `line_0eb3cd6687fd1a0eaa02c719`。
- 在 B 打开相同 MSFT 日线，绘图面板没有 A 的对象，撤销／重做均不可用；回 A 后仍为原对象 ID、清单数量 `1`，再次进入 B 仍未出现 A 的对象。
- 设置中可展开版本与主题，手动从跟随宿主切到浅色后，图表和设置面板显示浅色。此次未改变系统或日常 Desktop 主题，不将这一步称为宿主深浅主题自动切换验收。
- 再次重启后，B 的设置仍为 `Light`，自选／分组及宿主 profile 配置摘要仍与更新前一致。
- 最终 npm 候选通过真实 DSH Web `0.3.0-rc.1` 安装／认证验收；Codex 包启动 smoke、npm 发布 dry-run 与公开市场副本校验通过。dry-run 没有上传 npm 或触发镜像同步。

## 未覆盖

本次在新宿主验证的是原生界面绘图与普通 A/B 切换，未重新覆盖计算中／已准备未发送／已送达未回执三个切换时点、十分钟超时或真实丢包；相关旧宿主记录见[切换对话验收](https://github.com/FTShare-Lab/SuperKLine/blob/main/docs/conversation-switch-acceptance-2026-12-11.md)。模拟模型只用于建立测试会话，不代表真实模型自然语言选点能力已复测。未触碰日常 Desktop 配置或 QQQ 图。

## 发布边界

[PR #46](https://github.com/FtShare-Lab/SuperKLine/pull/46) 已通过最新一轮 12/12 检查，并以 merge commit `204c2d2` 合入 `main`。macOS Python 3.11 首次因 hosted runner 容量不足、未执行任何步骤而取消；单项重跑后通过。发布时仍须核对发行附件，再发布 npm 并校验官方源与镜像。

市场旧包映射恢复与跨包名迁移另由上游现有 PR 处理，本次发布不修改线上市场。

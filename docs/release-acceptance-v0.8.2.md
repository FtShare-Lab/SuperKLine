# 0.8.2 发布验收记录

2026-12-14（北京时间）。本版基于已合入 `main` 的品牌规范、Codex 标识和 DeepSeek Harness 只读自选接口，按维护者要求继续使用 `0.8.x` 修订版本。

## 已完成的功能验收

- 实现阶段 Node 563 项、Python 778 项通过，1 项跳过，另有 372 个子测试通过；构建、DSH TGZ、Codex ZIP、公开目录副本、品牌与 UTM 校验通过。
- 真实 DeepSeek Harness Web `0.3.0-rc.1` 独立 profile 安装：独立消费者读取授权分组，跨组重复标的保留；分页冲突、伪造调用方标识、只读不改数据与私有传输访问限制通过。
- 两次实际重启验证：开启状态快照和 scope 保留、旧 cursor 失效；关闭后消费者拒绝读取，原自选文件不变。详细过程见[共享接口验收](watchlist-sharing-acceptance-2026-12-14.md)。
- Codex 旧仓库地址更新与新安装标识通过真实 CLI 安装及 MCP 协议验收；保留内部 MCP、资源和存储标识。见[迁移验收](superkline-migration.md)。

## 发布门槛

最终 `0.8.2` TGZ 已在独立 DeepSeek Harness Web `0.3.0-rc.1` profile 安装，通过独立消费者、实际重启保留、旧 cursor 拒绝和关闭共享后拒绝访问验收。最终 Codex ZIP 的 Desktop／CLI MCP 启动、工具与资源及绘图准备 smoke 通过；npm dry-run 通过，未上传。

版本号、启动目录、Codex manifest、发行说明与公开副本统一到 `0.8.2`。候选仍须通过版本提交的 test／PR CI，合并 main 后检查 CI，再由标签发行流水线生成附件。核对下载附件的版本、内容与 SHA-256 后，使用同一 TGZ 发布 npm，并由发布脚本同步国内镜像、下载两侧附件比对 SHA-512。

本记录不将发布准备或 dry-run 当作 npm 上传、镜像同步或安装成功。实际公开状态以 GitHub Release 和 npm 为准。

## 验收边界

共享接口为同一 DeepSeek Harness 宿主内的只读、显式开启服务，现有下游插件仍需接入。不提供逐插件身份安全隔离、跨插件写入或 Codex 跨宿主同步。本轮没有执行原生 Desktop 新接口的 GUI 验收；真实 Web、协议测试与历史 Desktop 验收分别记录，不相互替代。

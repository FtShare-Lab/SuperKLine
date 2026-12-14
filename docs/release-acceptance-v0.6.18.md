# v0.6.18 发布验收

## 范围

在已发布 v0.6.17 与其后的社群二维码更新之上，新增只读安装日志诊断命令和中英文共享 profile 锁文件排障说明。使用现有 test 分支，经 test → main 的 merge commit 合入后才打标签，不改写已发布版本。

## 安装器问题的实测边界

- 本机 DSH Desktop 0.2.2-rc.3 内置 pnpm 11.28.5；反馈中的 profile、市场版本和 billion-context 安装状态与本机不同。
- 使用该桌面版自带 Node 24.21.0／pnpm 11.28.5，另取 npm 官方 pnpm 12.26.0，在隔离目录构造相同缺失条目。两种修复方法共八步后续冻结安装／K-Line 0.6.14 → 0.6.16 更新校验通过，保留 billion-context 与 @types/node 的版本；原有八个 profile 文件摘要未变。
- 单独 lockfile-only 存在成功退出但记录仍损坏的负例。未完整复现原日志末尾的策略异常，也未完成原反馈环境的桌面市场按钮验收；不能将此记录描述为宿主问题已修复。

## 本版验收要求

- 新增回归覆盖混合错误的诊断优先级、pnpm 12 错误格式、未知结果边界、输出脱敏、日志大小上限、Unicode／空格路径、无 profile 写入以及无网络／安装调用的实现范围。
- 完整 Node／Python 测试、构建、工具目录生成、FtShare 链接、公开快照、npm 与 Codex 打包检查；普通用户安装、真实 DSH 直接／嵌套安装与 Codex 启动验收。
- PR 的九组跨平台安装和两组真实宿主 CI 通过后合并；标签工作流复验并生成草稿附件。公开 GitHub Release 前核对下载附件与 SHA-256，npm 使用同一 TGZ，并验证官方和国内镜像的元数据及实际下载 SHA-512。

尚未执行的流程不计作通过；最终发布结果以本版 PR、标签工作流、发行附件和 registry 记录为准。

## 发布前本地结果

- 完整测试：494 项 Node 用例通过；Python 为 681 passed、1 skipped、361 subtests passed。随后补充修复 CLI 符号链接入口，并单独重跑全部八项诊断用例通过；最终候选仍须以 CI 的完整测试结果为准。
- 构建、生成目录、FtShare 链接与公开快照校验通过，依赖审计为零告警。
- 安装包中的只读诊断、Unicode／空格路径、原始日志不变及输出脱敏验收通过；普通安装包首次启动、真实 DSH 直接／嵌套安装、Codex 安装包启动通过。
- npm 发布 dry-run 通过，只是预演，不计作正式上传或镜像验收。

## 正式发布结果 · 2026-12-07

- [PR #34](https://github.com/FtShare-Lab/dsh_kline/pull/34) 使用 merge commit 合入 main；发布时 main、test 与 v0.6.18 标签均指向 `e55513947cf08026dd94e3af5be9e6b093148e59`。
- [PR CI](https://github.com/FtShare-Lab/dsh_kline/actions/runs/47786063906)、[main CI](https://github.com/FtShare-Lab/dsh_kline/actions/runs/47787738743)、[test CI](https://github.com/FtShare-Lab/dsh_kline/actions/runs/47787749759) 各 11 组全部通过。较早的重复 push 任务被取消，不计作通过。
- [标签发行流水线](https://github.com/FtShare-Lab/dsh_kline/actions/runs/47787757562) 通过，正式 TGZ／Codex ZIP 已下载核对版本、命令入口、脚本内容与 SHA-256，随后公开 [GitHub Release](https://github.com/FtShare-Lab/dsh_kline/releases/tag/v0.6.18)。
- [npm 0.6.18](https://www.npmjs.com/package/@ftshare-lab/dsh-kline/v/0.6.18) 已正式上传，使用同一份 GitHub TGZ；官方源与 npmmirror 的版本目录、实际下载均通过验收，10,867,025 字节的 TGZ 在两侧的 SHA-512 与本地发行附件一致。
- 已从公开 npm 在独立执行环境运行 `dsh-kline-doctor`，验证 Unicode 路径、JSON 诊断及输出脱敏；另在全新隔离 DSH Web profile 中按 npm 包名安装准确版本 0.6.18，完成 MCP／图表启动、登录会话与未认证／跨站拒绝验收。
- 这批文档补记不改写已经发布的标签或发行附件。原反馈环境的共享锁文件仍需就地修复；上述验收不等于原桌面市场更新按钮故障已解决。

正式附件 SHA-256：

| 附件 | SHA-256 |
| --- | --- |
| `dsh-kline-v0.6.18.tgz` | `4d01661ac34e55116a956ab5d63d9e8ad2315ad4f7f2bb062784bd5d50b4a7b1` |
| `ft-kline-v0.6.18.zip` | `5c44a0378f2ffa017a59ef4db4faa10b95f19e3f11d71516526ccbc35d0a683a` |

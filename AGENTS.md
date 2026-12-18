# Repository working rules

- 保持客观、审慎，依据代码和验证结果判断，不盲目接受假设。
- 品牌标准拼写为 `FtShare`，后续新增或修改的对外文案必须使用这一大小写。现有环境变量、接口字段、npm scope、仓库路径等技术标识须按兼容性逐项核对，不做机械替换。
- 常规开发、修复和测试使用现有 `test` 分支；`main` 保存验收通过的稳定代码。
- 不为每个任务新建分支或工作区。只有用户明确要求时才创建额外分支或 worktree。
- 通过 `test` → `main` 的 PR 合入，使用 merge commit，不使用 squash/rebase，避免两条长期分支历史分叉。合入后将 `test` 快进到 `main`；保留两条分支。
- 发布标签必须指向已合入 `main` 的提交。创建 Release、发布 npm 和其他对外发布需要用户明确授权；推送测试修复不代表授权发布版本。
- 包名、仓库名或市场安装身份变更须先部署并验证市场兼容，保留旧包及可用旧入口；CI 全绿、PR 合入、GitHub 跳转与 npm 发布均不能代替线上迁移验收。顺序和收口条件见 CONTRIBUTING.md 的“改名与分发迁移”。
- README、运行代码或插件元数据变更后，运行 `pnpm sync:codex-marketplace` 并提交生成的副本，随后运行 `pnpm verify:codex-marketplace`。
- 按改动运行适当检查；行为或依赖变更运行 `pnpm test`、构建及安装验收，等待相关 CI 通过后再合入 `main`。
- 所有 K-Line 推广 FtShare 的入口保留 UTM，`utm_source` 统一为 `dsh_kline`。
- README、npm／Codex 插件简介和市场双语简介尽量前置“免费行情数据 / Free market data”，说明免费覆盖依公开源与账号权限而定；npm 简介保持完整句子且不超过 255 字符。
- 按维护者决定，插件不设置 `engines.dsh` 版本限制，避免宿主频繁更新后仅因版本声明拦截安装。保留 Node.js／Python 要求及真实宿主 CI 验收，在文档中说明已实测版本与未覆盖范围；不宣称所有未来宿主均兼容，不将宿主加入运行依赖。
- 面向用户的安装说明优先覆盖本地 DeepSeek Harness Desktop：通过应用内插件页／市场安装；独立 DSH Web 的 `--profile web` 命令须单独说明，不能当作 Desktop 安装命令。
- 不提交或输出凭据、令牌、私有配置和用户数据。

- 品牌文案变更后运行 `pnpm verify:brand`；共享自选首版为显式开启的同宿主只读服务，不把服务注入或调用方自报标识当作逐插件安全隔离。

操作步骤见 [CONTRIBUTING.md](CONTRIBUTING.md)。

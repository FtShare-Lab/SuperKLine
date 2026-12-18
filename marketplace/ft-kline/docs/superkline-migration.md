# Super K-Line 改名与旧用户迁移

`superkline@0.8.0` 已发布，官方源与镜像均已验证。公开市场迁移兼容正在上游 PR #22526 接入，尚未切换。旧包 `@ftshare-lab/dsh-kline@0.7.1` 用户继续保留原安装，等待迁移提示，无需现在卸载或另装。

## 0.8.0 → 0.8.1

`0.8.1` 移除 DSH 宿主版本限制，解决 `0.8.0` 被 DSH `0.3.0-rc.1` 按版本声明拦截的问题。已使用 `superkline` 的用户在同一 Desktop 插件页更新并按提示重启，无需卸载或改包名。遇到拦截时请保留配置，更新到 `0.8.1` 或后续版本。此更新不替代下述旧 scope 包的市场迁移。详见[更新说明](release-notes-v0.8.1.md)与[验收范围](release-acceptance-v0.8.1.md)。

## Desktop 老用户从 0.7.1 升级

适用于在 DeepSeek Harness Desktop 市场通过 npm 安装的用户。公开市场切换前请继续使用 0.7.1。还没看到迁移按钮时，不用卸载或另装。

1. 上线后，在日常使用的同一 Desktop 配置中打开「插件市场 → 已安装」，找到原来的 K 线插件。
2. 点 **Migrate to new name**，核对新包名为 `superkline`，再点 **Migrate and update**。
3. 看到 **Updated — restart to apply** 后，完整退出并重开 Desktop。确认只有一个 K 线插件处于启用状态，再打开自选，核对分组、顺序和行情源设置。无需重新输入已有的持久化 Key。
4. 如果自选或配置看起来为空，先核对当前 Desktop 配置与升级前是否相同。保留原配置，不要清空数据或删除旧目录。历史绘图的恢复条件见[自选工作流说明](watchlist-workflows.md)。

## 其他安装方式与兼容范围

- DSH 市场通过条目的 `previousNpm` 识别旧包。普通 npm 更新不会跨包名迁移。
- **Codex 用户**：已发布 ZIP 和旧版本标签仍使用 `ft-kline`；含本次改动的源将安装标识统一为 `superkline@ftshare`。请按下文切换说明处理，不同时启用两份。MCP、运行时与存储标识保留；Codex 会话数据仍遵循原有生命周期。
- **通过源码、压缩包或本地路径安装的用户**不属于上述 npm 来源迁移的覆盖范围。请保留原安装和配置，不要同时启用新旧两份。
- 切换浏览器、访问端口、宿主配置或清除站点存储可能改变可见的界面偏好。此次改名保留原存储键、路由、工作台标识和 `DSH_KLINE_*` 环境变量。

## Codex 插件标识切换

本次将 Codex 安装标识由 `ft-kline@ftshare` 改为 `superkline@ftshare`，新构建的 ZIP 本地源相应改为 `superkline@ftshare-local`。没有改写已发布的新旧版本资产：`v0.8.1` ZIP 和旧标签仍使用 `ft-kline`。执行前先检查当前源目录是否已包含 `superkline`；固定旧标签的源需要先切换跟踪目标。

仓库改名与插件改名是两件事：GitHub 旧地址会跳转至 `FtShare-Lab/SuperKLine`；插件名称变化则会产生不同的安装身份，不能承诺普通更新会自动改名。MCP 名称 `ft-kline`、资源 URI、运行时缓存位置与环境变量保持兼容，不改动用户凭据文件。Codex 的插件安装缓存仍按新标识单独建立；新身份可能需要重新授权，连接内存状态不承诺跨会话迁移。

含新标识的源的切换步骤：

1. 检查旧源跟踪的是 `main` 还是固定版本标签。固定在 `v0.6.8` 等标签的源，刷新仍会留在该标签，这是固定版本的预期行为。
2. 如需改为跟踪 `main`，先用 `codex plugin marketplace remove ftshare` 移除源登记，再运行 `codex plugin marketplace add FtShare-Lab/SuperKLine --ref main`。这里只重登记源，不使用 `codex plugin remove` 卸载旧插件。
3. 运行 `codex plugin marketplace upgrade ftshare`，再安装 `codex plugin add superkline@ftshare`。在插件页停用旧 `ft-kline` 安装，仅启用新标识；重新打开会话，确认没有重复工具。目录刷新与安装更新是两个独立步骤。
4. 若当前源仍不含 `superkline`，继续保留原插件并检查所跟踪的版本。不要把找不到 `superkline` 当作凭据或行情数据丢失，也不要清空缓存、设置或自选来解决。

## Codex plugin ID transition

Sources containing this change use `superkline@ftshare` (`superkline@ftshare-local` for newly built ZIPs). Published v0.8.1 ZIPs and old tags retain `ft-kline`; no published asset is rewritten. Confirm the current source catalog contains `superkline` before installing the new identity. A repository redirect does not rename an installed plugin. After refreshing the source and installing the new identity, disable the old one in the Plugins page and start a new session; do not enable both. MCP, resource and runtime/storage identifiers stay unchanged. A source pinned to an old tag must be re-registered with `--ref main` to follow new versions; refreshing a tag does not move it to `main`.

## 维护者的切换顺序

1. 在 `test` 准备新包和兼容方案，通过 CI 与临时 Desktop 迁移验收，按 merge commit 合入 `main`。保留旧包、旧入口、存储位置及需要兼容的技术标识。
2. 先由市场维护者部署兼容逻辑、刷新探测缓存，验证公开目录的旧入口持续可用。PR 提交、CI 全绿或合入均不能代替部署验证。
3. 获准发布新包后，核对官方 npm、镜像、按包名安装与启动；同时保持旧入口可用。
4. 开启市场迁移提示，从旧安装走真实线上迁移并重启，核对无需手动卸载、只启用一份、自选／分组／持久化配置保留，以及失败后的恢复路径。没有完成这一步，不宣布市场迁移完成。
5. 迁移上线且验收通过后，再安排仓库名和宣传入口切换。改名前验证市场归属校验可处理新旧仓库地址，改名后立即复查公开目录、安装及更新；必须提前改名时，先部署并验证维持旧入口的兼容映射。
6. 保留旧包与旧入口过渡，确认迁移稳定后再收尾。旧映射为空或用户数据核验失败时，先停止切换并恢复旧入口，不要求用户通过卸载重装解决。

## DSH Desktop 市场迁移实测

2026-12-10，macOS 上的 DeepSeek Harness Desktop `0.2.2-rc.5`、Plugin Market `1.86.1`。候选包为 `superkline@0.8.0-dev.20261210.7`，来自提交 `764dccd`。使用独立 Desktop 配置、Electron 用户目录、插件状态与凭据文件。市场目录和候选包由本机只读测试源提供，旧包的 SHA-512 与官方 npm 的 v0.7.1 记录一致。

1. 在 Desktop 的 **Plugins → Add plugin** 按 npm 名称安装并启用 `@ftshare-lab/dsh-kline@0.7.1`。在旧插件中写入三只自选、两个自定义分组和一个仅用于离线验收的行情源 Key，在设置中选择深色主题和绿涨红跌。
2. 在 **Plugin Market → Installed** 找到旧包的 v0.7.1 行，点 **Migrate to new name**。弹窗列出旧包和新包 `superkline`，点 **Migrate and update**。过程中没有手动卸载，也没有在发现页另装新包。
3. 市场显示 **Updated — restart to apply**。选 **Apply on next restart**，完整退出测试 Desktop，再以相同配置重新启动。市场中只有新版 K 线插件，状态为 **Enabled / Up to date**。

| 核对项 | 重启后的结果 |
| --- | --- |
| 自选与分组 | 与旧插件读回的完整记录逐项一致，包括分组和标的顺序。在新版侧栏切换“沪深观察”看到招商银行、平安银行，切换“长线跟踪”看到贵州茅台。默认分组也保留。 |
| 行情源配置 | 配置文件 SHA-256 未变，新插件报告已配置且已持久化。使用测试 Key，未验证真实账号的联网行情权限。 |
| 界面偏好 | 设置仍显示深色主题、绿涨红跌，插件首次引导未重现。 |
| 宿主状态 | 直接依赖和启用清单中只有 `superkline`，旧包安装目录不存在，新插件能实际打开。 |

以下截图记录当次测试的候选版本，后续调整了界面显示名。

[迁移确认框](images/superkline/desktop-migration/02-confirm.png) · [重启后的自选侧栏](images/superkline/desktop-migration/04-restored-watchlist.png) · [重启后的市场状态](images/superkline/desktop-migration/05-market-after-restart.png)

本次覆盖独立 npm 安装的 macOS Desktop。公开目录尚未切换，未测实际发包后的镜像同步、版本冷却期、Windows 或组合包升级。

## 复现 DSH Web 验收

使用公开 v0.7.1 的原始 npm 压缩包、从本分支构建的新包，以及独立的 DSH Web 配置。测试从本机只读 npm 测试源提供这两个包，模拟市场条目的 `previousNpm`，调用真实市场迁移接口并重启宿主。测试不发布包，不访问已有用户的配置。宿主为 DSH Web 0.2.2-rc.5，市场插件为 dshmarket 1.86.1。

```sh
npm pack @ftshare-lab/dsh-kline@0.7.1 --pack-destination "$TMPDIR"
node scripts/build-release-package.mjs "$TMPDIR/superkline-test.tgz"
node scripts/smoke-superkline-migration.mjs "$TMPDIR/ftshare-lab-dsh-kline-0.7.1.tgz" "$TMPDIR/superkline-test.tgz"
```

`DSH_KLINE_TEST_DSH_BIN` 指向宿主的 `lib/bin.js`，`DSH_KLINE_TEST_VENV` 指向安装了项目 Python 依赖的虚拟环境。设置 `SUPERKLINE_TEST_PLAYWRIGHT` 为 Playwright 模块路径，并用 `SUPERKLINE_TEST_CHROME` 指定 Chromium 可执行文件，可同时执行浏览器验收。

2026-12-10 本地验收通过。市场的更新检查为已安装的旧包返回了迁移目标 `superkline`。确认迁移并重启后，两个分组、三只自选的完整记录与顺序一致；测试用行情源配置文件摘要未变，新版能读到配置。宿主只注册了新版，旧包已从该配置的直接依赖中移除。浏览器验收使用同一地址和浏览器上下文检查深色主题、涨跌颜色、欢迎页状态和自选侧栏。

## English

superkline@0.8.0 is published and verified on the official registry and mirror. Public catalog migration is pending upstream PR #22526. Existing users should keep their v0.7.1 installation until the migration offer is deployed. For npm installations managed by the DSH market, confirm the source migration there and restart the same host profile. No manual uninstall or second installation is required. A plain npm update cannot switch package names. Released Codex versions still use `ft-kline@ftshare`. Sources containing this change use `superkline@ftshare`; see the transition below. The MCP and runtime identifiers remain unchanged. Local checkouts and archive installs are outside the DSH market migration test.

The smoke test above uses the released old package, a locally built candidate, an isolated DSH Web profile, and the real market migration handler. It compares watchlists and provider configuration across a restart. Its optional browser checks cover theme, price colors, onboarding and the watchlist panel at the same origin. A separate macOS Desktop 0.2.2-rc.5 test used the Installed tab in Plugin Market 1.86.1 to migrate v0.7.1 to the local candidate. After a full app restart, all three symbols, the default group and two custom groups, provider settings, theme and price colors were retained. Only the new package was enabled. The test used a synthetic key and an isolated catalog.


## 推送测试分支前复核（2026-12-11）

用官方 npm 完整性摘要核对旧包后，在临时 DSH Web 配置中运行市场迁移回归。候选包与日常 Desktop 安装的 `daea99e` 构建一致。旧包 v0.7.1 收到从 `@ftshare-lab/dsh-kline` 到 `superkline` 的改名提示，真实市场迁移接口完成更新。重启后只启用新版，自选、分组归属和持久化行情源配置均通过比对。

本次使用本地测试目录与测试凭据，未改公开市场。原生 Desktop 市场界面和外观偏好的实测见上文。日常 Desktop 另行验证了本地包原位升级；该安装方式不经过市场。

## 仓库改名后核对（2026-12-12）

GitHub 已将仓库更名为 FtShare-Lab/SuperKLine，旧网页返回 301，旧 API 与 Git 地址均可定位到新仓库。核对时 main 和 test 均指向 172681b。维护者本地 origin 已改为新地址。

使用两个临时 CODEX_HOME，分别通过旧地址和新地址添加 main 上的市场源，再执行真实插件安装。两者均安装 ft-kline@ftshare、版本 0.8.0。保留旧地址配置的临时市场源执行 upgrade，成功刷新且 errors 为空。没有更改日常 Codex 或 Desktop 配置。此结果验证当前 Codex CLI 的市场读取、安装与刷新，不替代各客户端版本的 GUI 自动更新验收。

Release packages 和 Cross-platform install 两条 workflow 在新仓库保持 active。发行脚本使用当前仓库及 origin，没有旧仓库名的固定引用。新仓库的 latest release 仍为 v0.7.1，原 TGZ、ZIP 和两份校验附件的记录都能读取。改名没有触发新版本发布，未执行发行 workflow，故未来标签触发的完整发行仍须在授权后验收。

README、使用指南、图表帮助入口和最新版本查询地址改为新仓库。旧存储键、环境变量、安装标识和 utm_source=dsh_kline 保留。公开 npm 安装说明继续使用稳定版旧包，市场迁移尚未切换。

链接调整后的完整回归通过，Node 552 项，Python 776 项及 372 子测试，1 项跳过。构建、市场副本、DSH 临时 Web profile 安装和 Codex ZIP 全新安装检查通过。本轮未执行新 tag、npm 上传或公开市场切换。

## Codex 旧源与新标识验收（2026-12-14）

使用本机 Codex CLI `0.177.4` 检查日常已安装源。源地址确为旧仓库 `https://github.com/FTShare-Lab/dsh_kline.git`，插件为 `ft-kline@ftshare`、版本 `0.6.8`；源安装记录固定在 `v0.6.8`，提交为 `720df7f`。

- 初次执行真实 `marketplace upgrade ftshare` 返回无错误，但再次安装仍为 `0.6.8`：固定标签不会自动变成 `main`。
- 保留旧 GitHub URL，使用 CLI 重登记源并指定 `--ref main`，再执行目录刷新和 `plugin add ft-kline@ftshare`。日常安装成功更新到 `0.8.1`，源提交为 `814267225077e0c0fdcfb37b944d634485679997`，与新仓库 `main` 一致。源记录仍保存旧 URL，证明通过仓库跳转完成更新。
- 在临时 `CODEX_HOME` 中安装真实旧版 `0.8.1`，移除该临时环境的旧插件后，将源切换到本分支本地目录并安装 `superkline@ftshare`。CLI 返回正确新标识，启用列表仅一项；两份插件 manifest 均为 `superkline`，MCP 名称仍为 `ft-kline`。本次未将日常插件换成未发布的新标识。
- 日常安装缓存、候选 ZIP 与候选市场目录分别通过隔离的 Desktop/CLI MCP 启动验收：首次工具目录、运行就绪、health、合成行情分析，以及 Desktop 的资源读取和受保护绘图准备。测试未请求真实账户行情或写入真实图表。

完整回归通过：Node 552 项；Python 776 项、372 子测试，1 项跳过。构建、候选 ZIP 和市场副本校验通过。

这是 CLI 安装/更新与 MCP 协议验收，不代表已经验证所有 Codex 版本的 GUI 更新按钮、原生图表像素或自动改名。新标识仍为未发布候选；本轮没有创建版本标签、GitHub Release 或上传 npm。

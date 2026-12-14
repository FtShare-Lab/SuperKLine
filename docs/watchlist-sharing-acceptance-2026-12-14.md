# 品牌统一与跨插件只读自选验收 · 2026-12-14

基线 `aecffcd`，在现有 `test` 分支开发。包版本仍为 `0.8.1`，以下均为未发布候选；未创建 tag、GitHub Release 或上传 npm。

## 本地自动检查

- Node 563 项通过；Python 778 项、372 子测试通过，1 项跳过。
- 构建、DSH TGZ、Codex ZIP、187 文件的独立 Codex 市场副本一致性检查通过。
- `pnpm verify:brand` 覆盖展示文本与元数据；`pnpm verify:ftshare-links` 验证现有推广入口的地址与 `utm_source=dsh_kline`。
- Python 提供方中仅为品牌替换的文件，经 AST 对照确认品牌字符串归一化后结构不变。npm 版本、运行依赖、引擎要求未改变，简介保持完整且少于255字符。
- 不篡改实际仓库/SDK URL、环境变量、法律归属和历史截图；当前界面和工具描述使用 FtShare。外部上游原始内容不属于本仓库可改写的文案。

## 真实宿主与独立消费者

本机独立 DeepSeek Harness Web `0.3.0-rc.1`、Node `25.2.1`、Python `3.13.2`。通过真实 `dsh plugin --profile web add` 安装候选 TGZ，再由宿主配置加载独立消费者示例和测试探针。测试使用全新临时 DSH_HOME、存储与运行目录，没有修改日常 Desktop 配置、凭据或真实自选。

| 项目 | 结果 |
| --- | --- |
| 服务发现 | 消费者通过 Cordis 注入 `superkline.watchlist.v1`，能力报告 v1/read=true/write=false。 |
| 同一集合 | owner 用原客户端保存3组4条归属；消费者得到授权的2组3条，同票跨组不丢失，名称与顺序一致。 |
| 分组限制 | 未授权组返回 `watchlist_permission_denied`；不返回该组名称、条目或计数。 |
| 自报身份 | 额外 `plugin_id` 参数无效，不会扩大权限。此测试不是逐插件身份认证。 |
| 分页 | 分组内分页完整、顺序一致；cursor 绑定快照与过滤条件。 |
| 集合变化 | owner 修改后，旧 cursor 返回 revision 冲突而非部分新结果，消费者刷新后得到当前版本。 |
| 无写入 | 消费者多次读取后，owner 读回的完整自选状态与最后一次 owner 保存结果一致。 |
| 无公开新路由 | 浏览器即使已通过 owner 登录，也不能调用新的私有 `watchlist_read_v1` 路径；返回404。 |
| 宿主重启 | 真正结束宿主并重新启动，消费者重新注入后读回相同快照与存储作用域；旧 cursor 被拒绝。 |
| 关闭共享 | owner 关闭共享并再次重启，capabilities.read=false，消费者读取被拒绝；原自选文件保持原内容。 |
| 原访问控制 | 原 HTTP 路由仍拒绝未登录和跨站请求；新服务不暴露后端令牌、凭据或绝对路径。 |

首轮重启验收因测试脚本把已退出宿主留下的 locator 也计入“当前服务”而阻塞。已修正脚本为按当前宿主 PID 选择 locator，并完整重跑通过；没有清空生产数据或改变存储恢复规则来让测试通过。

## Codex

候选 ZIP 通过 Desktop/CLI MCP 协议启动、首个工具目录、资源读取、合成行情分析与受保护绘图准备验收。品牌文案和 `superkline` 安装标识保留一致。Codex 自选继续处于连接内存，本轮没有实现或宣称跨宿主共享；该协议检查不是原生 GUI 像素验收。

## 复现隔离 Web 验收

以下仅为开发验收，不是日常 Desktop 安装命令。先准备安装了项目依赖的测试 Python，以及相应版本的独立 DSH CLI：

```sh
pnpm build:sidebar
pnpm pack:release
DSH_KLINE_TEST_DSH_BIN=/path/to/dsh/lib/bin.js \
DSH_KLINE_TEST_PYTHON=/path/to/test/python \
DSH_KLINE_PYTHON=/path/to/test/python \
DSH_KLINE_RUNTIME_MODE=external \
node scripts/smoke-dsh-profile.mjs release/dsh-kline-v0.8.1.tgz --watchlist-sharing
```

三版宿主的 CI 已加入此验收，远端结果应以本次提交的实际检查为准。生产金融工作台等下游尚未接入；同进程受信任插件的共享配置不等于逐插件 ACL。跨插件写入、跨设备同步及 Codex 桥接均未实现。

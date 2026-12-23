# 官网入口与渠道统计

图表顶部「FtShare」打开设置，未授权时可直接发起 OAuth。欢迎页和设置页分别提供 OAuth、官网及手动配置入口。申请 Key 的登录链接在登录后返回 API Key 管理页。官网和 OAuth 是两条独立路径，需要分别核对到站和注册归因。

## 前往 FtShare

官网、登录回跳与 OAuth 授权页使用 `utm_source=dsh_kline`、`utm_medium=AI`。已登记的 `utm_campaign` 为 `dsh`、`codex` 和 `workbuddy`。FtAi Desktop 独立使用 `ftai-desktop`，需向后台确认登记。按钮位置仅供本地计数，不加第四个 UTM 参数。

这些标签随链接交给官网。插件不上传 Key、行情、对话或安装记录。我们验证链接携带字段，无法从插件端独立确认 FtShare 内部是否完成注册、付费归因；本轮未登录用户账号或修改官方统计后台。

## 本地验收与导出

在宿主进程的环境中显式设置 `SUPERKLINE_METRICS=local` 并重启宿主。移除该变量、重启即可关闭。默认关闭。使用项目 Python 环境在仓库根目录执行下列命令，在使用分析看板选择「导入数据」。

```sh
python -m core.usage_metrics > "$HOME/Downloads/superkline-usage.json"
```

- 本地按北京时间、宿主、固定事件名累加。写入时裁剪至 30 个自然日，导出也只读这一窗口。FtAi 的隔离配置单独读取。导入文件由浏览器本地解析，刷新即清除。仅反映导出机器上的宿主配置。
- `chart` 记录图表生成。`chart_attempt` 从面板接到开图开始，`chart_visible` 需要可见页面、图表尺寸和已加载 K 线。手动、宿主和自动开图分列。首次事件表示保留期内首次观察，不能推断安装时间。未启动 Python、预先失败、关闭面板或写入失败可能漏记。
- `ref_*` 记录外链点击，包含文档和来源仓库。`oauth_*` 区分发起、打开浏览器、授权结果与取消。`ftai_host_auth` 按工作进程首次取得已有宿主凭据计。Key 验证、行情使用、授权和新增付费是不同事件。
- 对账时请按来源、宿主、日期和事件类型分别汇总。核实首页和 OAuth 经过登录回跳后，官网是否保存三项参数。注册和首次付费须按后台确认的数据独立去重。没有对应数据时留空，不把本机点击除以全站人数。

## 插件安装与下载入口

README 直接提供 DSH Desktop 安装步骤、可复制给 Agent 的安装提示，以及 Codex 安装命令。DSH 的 npm 包名为 `superkline`；Codex 插件标识为 `superkline@ftshare`。发行附件直达 GitHub Releases，包信息直达 npm。

推广链接继续使用 `utm_source=dsh_kline`。GitHub README 中的外链使用 `utm_medium=github`、`utm_campaign=evergreen`；前往 FtShare 官网的链接保留前述 `AI` medium 与宿主 campaign。npm 下载量不代表独立安装人数。

## 全入口校验

K-Line 的官网、注册／登录、申请 Key、API 文档、SDK／MCP 来源说明，以及中英文 README 与指南中的官网链接统一携带 `utm_source=dsh_kline`、`utm_medium`、`utm_campaign`；登录回跳地址也保留这些标签。`verify:ftshare-links` 在构建与打包时检查当前可点击的文档和静态页面链接，测试覆盖 DSH／Codex／WorkBuddy 动态入口与来源说明。旧版本发行记录保持原样。

## 官方网关请求归因

DSH、Codex、WorkBuddy 和 FtAi Desktop 默认开启，仅给已有的官方 FtShare SDK 数据请求附加固定的产品来源、媒介和宿主渠道。在宿主进程设置 `SUPERKLINE_GATEWAY_UTM=0` 并重启即可关闭，移除该变量或设为 `1` 可恢复。此开关独立于本地行为统计，不上传本地计数，不新增取数请求。自定义网关、其他数据商和已有渠道配置保持原样。

DSH 使用已核实的活动编号 `dsh_kline-chennel`。Codex、WorkBuddy 和 FtAi Desktop 只带来源、媒介和宿主渠道。FtAi Desktop 的渠道名为 `ftai-desktop`，登记和实际落库尚待核实。按来源、渠道、路径、日期核对网关请求。后台刷新、重试、分页和预取都可能产生请求，不能用请求数推算人数、点击数、注册或付费。验证时先确认报表已覆盖测试日期。

## 接口档位和使用统计

本地统计按 [FtShare 四档套餐接口表](https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) 核对版本与路径。2026-12-23 已核对 17 条常用路径。只有官方 SDK 的已知接口成功返回非空记录才累计对应档位。工作台按每个宿主配置、每个北京时间自然日，展示观察到的最高接口档位。没有匹配证据时列为未知。

| 请求举例 | 接口所在档位 |
| --- | --- |
| 股票、指数日 K | 免费版 |
| 股票、指数和 ETF 历史分钟行情、港股 K 线 | 基础版 |
| 新闻语义搜索、K 线形态标注 | 进阶版 |
| 股票实时分钟 K 线 | 专业版 |

自动加载也可能产生调用，账号切换、试用和宿主授权可能影响观察结果。仅使用免费版接口也可能来自付费账号。实际套餐、付费与转化应由 FtShare 后台确认。统计无需额外试探接口，不记录标的、凭据、用户标识、响应内容或原始错误。

SDK 调用按返回数据、空结果、未识别、认证异常、权限或额度受限、限流、网络异常及其他失败分类。超过 3 秒单列。连接检测、本地缓存、第三方客户端和单独下载原图不计入该 SDK 统计。网关请求仍可能包含探测、重试、分页及原图。形态面板打开、刷新、翻页、改日期、原图点击和成功展示分别计数。

## 工具诊断和私有工作台

开启本地统计后，DSH、Codex 和 WorkBuddy 会按搜索、取数、分析、已有数据导入、扫描、绘图和指标七类统计选定 MCP 工具的执行次数。失败、超过 3 秒和成功复用 FtShare MCP 数据单列，可能重叠。工具调用量、网关请求量和成功开图数分别统计。独立的第三方 MCP 客户端不受插件控制，导入数据时不会重新取数。

工作台按 UTC 日读取 npm 的 `superkline` 和 `@ftshare-lab/dsh-kline` 下载量。重试、升级与自动化都可能产生下载。网关和插件行为分别使用最近一次完整汇总，缺失时留空。单份插件汇总仅代表导出它的本机配置。

维护者可在可信内网环境运行以下命令。默认只预览。网关报表需按 `utm_source,utm_campaign,path,day,count` 聚合，日期为北京时间 YYYY-MM-DD，列顺序不限。使用已覆盖的最后一个自然日作为截止日期。只保留 `dsh_kline`，将路径归入文档、API、MCP 或其他，不保留原始路径。

```sh
python scripts/sync_insights.py --gateway-csv "$REPORT" --through "$LAST_DAY"
python scripts/sync_insights.py --metabase-card "$CARD_ID" --through "$LAST_DAY"
python scripts/sync_insights.py --usage
```

第二种方式需要已保存的只读 Metabase 问题，列名同上。由运行环境提供 `SUPERKLINE_METABASE_URL`（HTTPS 或本机 SSH 隧道）和只读 `SUPERKLINE_METABASE_KEY`。确保查询未截断、覆盖完整的 30 日窗口。不要复制个人浏览器 Cookie。

确认工作台仅所有者可访问后，配置 `SUPERKLINE_INSIGHTS_URL` 和对应站点的服务凭据 `SUPERKLINE_INSIGHTS_TOKEN`，在所选命令后添加 `--publish` 才会写入。凭据只能用于维护者的同步进程，不能写入客户端或发布包。每次覆盖所选来源的快照，重复导入不会累加。空报表和更早截止日期会被拒绝。请勿用多台机器轮流覆盖同一份行为汇总。

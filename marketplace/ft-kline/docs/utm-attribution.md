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

## 官方网关请求归因试验

默认关闭。在测试宿主进程设置 `SUPERKLINE_GATEWAY_UTM=1` 并重启，仅给现有官方 FtShare 行情请求附加固定的产品来源、媒介和宿主渠道。关闭时移除该变量。此开关独立于本地行为统计，不上传本地计数，不新增取数请求。自定义网关、其他数据商、FtAi Desktop 和已有渠道配置保持原样。

DSH 使用已核实的活动编号 `dsh_kline-chennel`。Codex、WorkBuddy 仅带三项已登记的标签，待确认是否需要另加编号。按来源、渠道、路径、日期核对网关请求。后台刷新、重试、分页和预取都可能产生请求，不能用请求数推算人数、点击数、注册或付费。验证时先确认报表已覆盖测试日期。

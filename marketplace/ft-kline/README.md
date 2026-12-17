<img src="assets/superkline-market.png" alt="超级K线助手图标" width="64" height="64" />

# 超级K线助手 · Super K-Line

用**免费行情数据**打开日 K，在 DeepSeek Harness、Codex 或 WorkBuddy 里边聊边看图。对比股票，让 AI 标出支撑位或画出趋势通道，再按需修改或撤销。也可以批量巡检一组标的。

部分 A 股、港股、美股的历史日 K 和指数行情可免 Key 体验。免费覆盖依公开源与账号权限而定。需要其他周期或更多行情时，可[免费申请 FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh)。

简体中文 · [English](README.en.md)

[![跨平台测试](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm 月下载量](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![最新发布](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

[自选巡检](#自选巡检) · [绘图清单](#支持哪些绘图) · [Agent 画线实测](#自然语言绘图实测) · [绘图工作台](#绘图工作台与价格形态) · [大盘与对比](#大盘与主图对比) · [安装](#安装) · [社群](#交流与反馈) · [文档](#文档)

**npm 安装名为 `superkline`，最新正式版本见上方 npm 与 Release 徽章。** 公开市场迁移仍待上线，已经安装 `@ftshare-lab/dsh-kline` 的用户请保留原插件，等待原条目的迁移提示，不要安装第二份。可查看[旧用户迁移说明与验收步骤](docs/superkline-migration.md)。

| 桌面宿主 | 最短安装路径 |
| --- | --- |
| DeepSeek Harness | [在插件页添加 `superkline`](#deepseek-harness-desktop推荐) |
| Codex | [复制一条命令，添加 FtShare 市场并安装](#codex) |
| WorkBuddy | [添加远程测试市场，再点安装](#workbuddy-desktop插件市场) |

[![开发版中的上证指数日 K 与指标](docs/images/superkline/chart.png)](docs/images/superkline/chart.png)

## 自然语言绘图实测

**「159509 画一下下降通道」**。自动筛选没有找到合格通道。Agent 接着从真实日 K 中选了三个锚点，先用 45 根 K 线核对贴合度，再画出右图的蓝色通道。左边可以看到原始请求和选点依据。

[![左侧是 159509 的画线请求，右侧是纳指科技 ETF 景顺日 K 上的蓝色下降通道](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

**保留 W-X-Y 折线，再加一条通道。** 在卧龙电驱（600580）的同一张日 K 上，蓝色六点折线和橙色下降通道同时保留。左侧对话列出了通道锚点，也指出了哪些 K 线越界。W-X-Y 是这次绘图使用的标注，插件没有据此判定波浪形态。

[![卧龙电驱日 K 上的六点 W-X-Y 折线与下降通道，左侧为 Agent 的锚点说明](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

可以这样提出需求：

```text
在当前日 K 上一次画 ABC 和下降通道；找不到合格形态的项目请说明。
只把选中 ABC 的 C 点价格改为 48，日期和其他锚点不变。
撤销刚才的修改。
打开卧龙电驱日 K，核对最近一个 ABC 波段候选，符合条件就画出来。
在同一张图上添加下降通道，保留已有 ABC 标注。
找最近一个符合规则的双底并画出来，说明现在处于什么状态。
显示最近 30 根已收盘日线的九转计数。
把“关键支撑”改成蓝色，并移到 30.8 元。
```

只想看依据时可以说“先分析”。要把结果放到图上，可以说“画出来并核对”。用户指定点位或候选时，优先使用其选择。

## 0.8.0 新增与改进

**按 ID 批量删除图形。** 可以让 Agent 先列出要删除的对象。全部通过校验时，预检会说明将删除几项。只要有一项缺少 ID、找不到或不可编辑，整批就不会生成候选。只做预检不会改图。

**从工作台打开当前图表。** 在支持工作台的 Desktop 右侧边栏点「＋」，选择「超级K线助手」，就能接着看当前图表。标的、缩放和绘图都保留。切走或关闭标签后，经典侧栏恢复原来的状态，默认偏好不变。[查看工作台高清原图](docs/images/superkline/workbench.png)。

自选侧栏新增「巡检当前分组」，按趋势、MA60位置、RSI温度出表，点开标的才切换图表；绘图面板支持保存规则模板与「箱体＋上下沿」整组应用、撤销。DeepSeek Harness 行情服务运行时可后台检查价格预警，关闭图表仍监测；退出或休眠停止，公开报价采样不能保证捕捉瞬时触价。Codex 共用巡检与模板计算，模板限当前 MCP 会话，暂不提供关闭后的后台预警。

详情与旧图形升级边界见[自选工作流说明](docs/watchlist-workflows.md)。参见 [0.8.0 更新说明](docs/release-notes-v0.8.0.md)。

## 设置与连接

DeepSeek Harness 首次使用时在侧栏显示「查看指南」，点击后才打开欢迎页。也可在设置中重新查看。

**复用本机 FtShare Key**（开发版）。打开「设置 → 数据源」，选择检测到的 SuperKLine 来源并确认。仅引用同一系统用户下三个插件自己保存的本机文件，后续更新同步生效。撤销仅取消当前宿主的授权，不删除来源。独立配置优先，授权可能暂时不生效。不会发现第三方凭据或 Harness 设置服务。

**独立配置 FtShare Key**（开发版）。在图表「设置 → 数据源」保留默认勾选的本机保存选项，点击「配置并测试」。DeepSeek Harness、Codex 和 WorkBuddy 各自保存，使用同一个系统用户和配置目录时，新对话、重启和插件更新后可复用。切换同一宿主内的账号不会隔离用量。取消勾选可临时使用，旧版临时 Key 不会自动保存。可在原宿主清除已保存的 Key。

Codex 使用本机明文文件 `~/.config/superkline-codex/ftshare.json`（macOS/Linux 目录权限 700，文件权限 600）。环境变量、指定文件和图表临时 Key 优先于本机保存的 Key。请勿把 Key 粘贴到对话中。

免费行情数据覆盖依公开源、接口与账号权限而定。详见 [v0.7.1 发布说明](docs/release-notes-v0.7.1.md)与[启动排障](docs/installation-troubleshooting.md)。

## 绘图交互（v0.6.12 起）

- **一次多图：** 一句话请求多个图形，或在绘图面板勾选「多图」。每次最多 8 项；合格结果整组显示，没有候选的项目单独说明。
- **直接修改：** 点击普通几何图形选中，拖动锚点或通过「修改」输入价格；也可以说“只修改选中 ABC 的 C 点”，保留原对象及其他锚点。
- **撤销／重做：** 使用工具栏或 `⌘/Ctrl+Z`、`⌘/Ctrl+Shift+Z`。一次多图按整组恢复，不回滚行情、指标或视口；历史保留本页会话最近 40 步，刷新后不继承。
- **日期与显示状态：** 自然语言接口直接提供交易所本地日期，美股自动处理夏令时。DSH 分别报告时间范围重叠、几何在画布内／部分裁剪／画布外；标签、遮挡和实际像素仍未自动核验。

已在 DSH 中实测 SLV 合格四点 ABC、局部修改及撤销，并用 QQQ 验证多图与整组撤销／重做。Codex 共用绘图规则并通过运行时及安装包检查；本轮未做 Codex App 图形界面实测。详见[发布验收](docs/release-acceptance-v0.6.12.md)。

## 自选巡检

在 DeepSeek Harness 中可要求“查看某组自选，只返回 MA 和 RSI 表格，不切换图表”。模型先读取自选明细，再调用只读 `scan_kline`（每批最多 50 个标的）。同票跨组只计算一次，保留输入映射；结果列出数据日期、来源、复权口径及单票失败。选定标的后再打开 K 线。Codex 也支持传入标的列表扫描。

扫描返回技术指标，不自动给出买入排序；历史交叉等详细分析留给少量选定标的。

工具文本同时包含实际数据；长列表的 `result_pagination` 提供 `data_result_ref` 和数组路径，可用 `read_data_result` 继续读取，不会再次请求行情。九转默认展示最近计数与完成事件，完整标记也可分页读取。撤销使用原操作应用成功后返回的 `history_session`，不是当前视图的 `context_ref`。

## 支持哪些绘图

对话和图表面板使用同一套绘图能力。自动绘图以**当前已加载的最近已收盘日线**为准，默认显示最新合格候选；也可以指定候选、日期和点位。

| 绘图工具 | 自动绘图 | 手动选点与自然语言操作 |
| --- | --- | --- |
| **水平线** | 查找近期高点／低点作为价位候选 | 指定价格，或点选 K 线；可作为支撑、压力或自定义价位 |
| **趋势线** | 查找近期符合条件的两点走势 | 指定两个时间与价位，创建或调整线段 |
| **平行通道** | 查找近期通道候选 | 选择三个锚点，调整边界及中线样式 |
| **平台框／箱体** | 查找符合边界接触与漂移条件的近期区间 | 框定时间和上下边界，调整名称、颜色及填充 |
| **斐波那契回撤** | 从近期波段寻找锚点 | 指定波段起终点及回撤比例，整组修改或删除 |
| **ABC 波段／ABC 浪标注** | 查找符合几何条件的 0／A／B／C 波段候选 | 自选锚点，或让宿主核对后落图；可单独修改指定点 |
| **双顶** | 识别顶部结构及后续状态 | 手动指定结构锚点，仍需满足识别规则 |
| **双底** | 识别底部结构及后续状态 | 手动指定结构锚点，仍需满足识别规则 |
| **头肩顶** | 识别双肩、头部与颈线 | 手动指定五个结构锚点，并校验形态 |
| **头肩底** | 识别反向头肩结构与颈线 | 手动指定五个结构锚点，并校验形态 |
| **平台突破／失效** | 冻结平台边界，标示待确认、突破确认及失效状态 | 自选区间使用普通平台框；状态由行情分析得出 |
| **九转计数** | 逐根显示上涨／下跌 1–9；行情变化后更新 | 由行情自动计数，可调整显示范围与样式 |

**ABC 是波段几何候选与折线标注，不等于完整艾略特波浪识别。** 价格形态与九转当前支持 A／港／美股已收盘日线；找不到合格候选时会说明原因，不强行绘制。

### 指标与更多标注

- **指标面板：** SMA、EMA、VOL、MACD、KDJ、RSI、BOLL、ATR、VWAP。SMA／EMA／BOLL 也支持由宿主计算并添加为独立指标对象。
- **自然语言标注：** 文字、数值、箭头与菱形图标、带标签折线；支持按名称或指定点继续修改。
- **进阶工具接口：** 条件价格序列、价带与条件柱线。具体输入、显示范围及限制见[函数与绘图说明](docs/chart-functions.md)。
- **图形管理：** 创建、选中、拖动普通几何锚点、改名、改色、删除与撤销／重做；同一张图可叠加多个对象。201 个 TA-Lib 函数可查询计算，只有已接入的图形与指标支持落图。

## 绘图工作台与价格形态

打开[绘图面板](docs/images/superkline/draw.png) → 选择工具 → **绘图**；勾选 **多图** 可一次请求多个工具。需要自行指定锚点时使用 **手动选点**，通过 **设置** 调整参数；图形直接展示，无需另行保存。关闭或收起面板不会删除图形，**清除** 位于绘图面板内。

### 箱体形成、突破与失效状态

微软日 K 实例：08/28—09/25 形成平台，10/06 确认上破。图上展示箱体边界与实际确认日期；后续行情不会扩大已经冻结的箱体。

双顶／底、头肩顶／底同样显示颈线及候选、确认、失效等状态。九转显示逐根计数，基础九转不包含完整 DeMARK 13 Countdown。定义与适用范围见[形态规则](docs/price-pattern-rules-v1.md)。

## 大盘与主图对比

### 把对比折线放进 K 线主图

搜索添加个股、指数或 ETF，将其走势作为背景折线叠加在主图中。主标的继续显示蜡烛图与指标，对比线可以分别隐藏或移除。

[![上证指数与沪深 300 对比](docs/images/superkline/compare.png)](docs/images/superkline/compare.png)

*对比线按共同基准归一化，比较累计涨跌幅；不直接比较不同标的的绝对价格，也不为对比线计算技术指标。*

### 大盘概览

浏览 A／港／美主要指数、板块排行和龙虎榜，点击标的进入图表，继续查看行情与资料。

[![免 Key 模式的指数行情概览](docs/images/superkline/market.png)](docs/images/superkline/market.png)

以上行情为本地 DSH Desktop 截图时的快照。

## 点位、复盘与资讯

| 功能 | 可以做什么 |
| --- | --- |
| **支撑与压力** | 在「点位」中分析参考价位、手动添加价位，并画在当前图上 |
| **区间复盘** | 查看指定区间的涨跌、回撤等统计，结合图表检查走势 |
| **资讯与公司资料** | 在行情旁查看新闻、公司资料与研究入口，覆盖取决于来源与权限 |
| **自选与分组** | 收藏、分组、排序、导入和批量打开标的；DSH 支持跨对话保留 |

[![DSH 自选分组与标的](docs/images/superkline/watchlist.png)](docs/images/superkline/watchlist.png)

**跨插件自选共享（0.8.2 起）：** 当前源码为 DeepSeek Harness 提供只读接口，可让其他受信任插件读取同一份分组与标的。本机用户需先开启共享，并可限制分组；Codex 自选仍限当前连接。见[接入说明](docs/watchlist-sharing.md)。

## 安装

### DeepSeek Harness Desktop（推荐）

打开 **插件 → 添加插件**，粘贴下面的 npm 包名。安装完成后点击 **立即启用**。宿主提示重启时再重启。

```text
superkline
```

#### 让 Agent 安装（复制提示）

也可以把下面这段话复制到 DSH 对话，让 Agent 帮你安装：

```text
请在当前 DSH Desktop 安装并启用 npm 插件 superkline；已安装则更新，保留自选、分组和配置，不卸载。若已有旧包 @ftshare-lab/dsh-kline 或金融工作台组合包，先检查迁移或升级入口，避免重复安装。需要授权或重启时提示我。
```

Agent 需具备插件管理或终端权限；安装确认和重启按宿主提示完成。

**旧包用户：** 已安装 `@ftshare-lab/dsh-kline` 或金融工作台组合包的用户，请通过原条目或组合包更新，不要另装第二份。见[升级指引](docs/superkline-migration.md)。

安装后，点击右侧**蜡烛图按钮**，或发送「打开招商银行日 K」。也可从右侧工作台 **＋ → 超级K线助手** 打开，默认入口可在 **设置 → 图表界面** 调整。已经从宿主市场安装的用户可在 **插件市场 → 已安装** 查看更新。

[![在 DSH Desktop 工作台标签中打开上证指数日 K](docs/images/superkline/workbench.png)](docs/images/superkline/workbench.png)

### Codex

安装 Node.js 22.19+ 和 Python 3.11+ 后，把这一行复制到终端。它会添加 FtShare 市场并从 `main` 安装正式插件。

```bash
codex plugin marketplace add FtShare-Lab/SuperKLine --ref main && codex plugin add superkline@ftshare
```

若已添加 FtShare 市场，可在 Codex 的 **Plugins** 中选择 **Super K-Line → Install**。也可将 `codex://plugins/install/superkline?marketplace=ftshare` 粘贴到浏览器地址栏，打开 Codex 的安装确认页。该地址依赖已添加的市场源。[Codex 安装链接说明](https://learn.chatgpt.com/docs/app/commands#plugin-install)

**让 Agent 代装：** 也可复制以下提示到支持插件管理的 Codex：

```text
请为当前 Codex 添加插件源 FtShare-Lab/SuperKLine（main 分支），安装 superkline@ftshare。已有则更新；若仍是旧标识 ft-kline，先按仓库迁移说明切换，仅启用一份并保留现有配置。需要授权或重启时提示我。
```

在 **Codex → 这台电脑** 开新对话，请求「打开招商银行日 K」。正式版 0.8.2 可点击图卡的展开箭头。当前 `test` 候选版首次开图会自动请求右栏，已在 Codex 桌面验收展开后内嵌图卡会收起。自定义 MCP 可将 `FT_KLINE_CODEX_SURFACE` 设为 `panel` 启用自动请求，或使用 `inline` 保留手动展开。旧版 `ft-kline` 用户请先看[切换说明](docs/superkline-migration.md#codex-插件标识切换)，避免同时启用两份。

在 ChatGPT Work 中能 @ 插件但工具数为零时，请切换到本机 Codex 检查 MCP 工具目录。返回 `runtime_preparing` 时，等待依赖就绪后重试只读请求。绘图结果未知时先查状态。[上游反馈](https://github.com/openai/codex/issues/68527)

### WorkBuddy Desktop（插件市场）

**当前可从远程测试市场安装。** macOS WorkBuddy 5.13.2 可使用宿主自带的 Node.js 和 Python。登录 WorkBuddy 后即可安装，首次开图联网准备依赖。用公开行情体验无需先配置 FtShare Key。

1. 打开 **专家·技能·连接器 → 技能 → 套件**，点市场标签右侧的 **＋**。
2. 粘贴下方的地址并提交。WorkBuddy 会直接下载 ZIP。
3. 选 **ftshare → superkline → 安装**。新建任务，发送「用 SuperKLine 打开上证指数日 K」。
4. 第一次开图会先在对话内加载，右栏图表渲染后，原图卡收为一行。若宿主仍停在「新标签页」，在该页的 **产物** 下选 **上证指数 · 000001.XSHG**。

```text
https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/test.zip
```

已有手动 SuperKLine 连接器时，先保留原配置并停用该连接器，避免加载两份。独立的 FtShare 行情连接器可以照常使用。若首次调用显示运行时正在准备，等它就绪再重试开图。若桌面没有提供可用的内置运行时，再按[安装排障](docs/installation-troubleshooting.md)补齐 Node.js 22.19+ 和 Python 3.11+。

市场安装从 WorkBuddy 已安装插件页管理。托管独立安装可在图表的 **设置 → 版本与更新** 准备升级，下次重连启用新版。[安装来源与升级说明](docs/guide.md)

导入已有行情时，`analyze_kline_rows` 的 `time` 支持 Unix 秒，非分钟线也支持 `YYYY-MM-DD`（按东八区零点解析）。使用 `compact=true` 保留图表并返回根数、末收和来源，跳过未指定的指标与计算。

开图时若发现其他宿主保存的 SuperKLine Key，可点「查看来源」选择并授权复用。只需保存一次，接收方分别授权。也可在「设置 → 数据源」撤销。

普通开图时，WorkBuddy 技能优先使用同任务内匹配且足够新的行情，或通过宿主可用的已授权 FtShare MCP 查询。也可说「用刚才 FtShare 返回的日线画 Super K-Line，保留数据来源」。只导入匹配的行情快照，不复制凭据。技能本身不保证数据权限，图内刷新仍使用图表自己的数据源。

### WorkBuddy Desktop（本地自定义连接器）

使用包含 WorkBuddy 入口的源码目录或解压后的 FtShare MCP 插件 ZIP。请保留该目录。DeepSeek Harness 的 npm 包继续用于 Harness。先安装 Node.js 22.19+ 和 Python 3.11+，在目录中执行以下命令。

```bash
node scripts/run-workbuddy.mjs --bootstrap-runtime
node scripts/run-workbuddy.mjs --config
```

第一条命令在独立目录准备 Python 依赖。第二条仅输出本机 JSON，不修改设置。在 WorkBuddy 的「专家·技能·连接器 → 连接器 → 自定义连接器」中合并输出的 `mcpServers.superkline`，保留已有连接，确认本机路径后信任并启用。移动目录或更换 Node 后重新生成配置。连接超时时先检查第一条命令是否成功，再重连。显示 `runtime_preparing` 时等待准备完成，未知结果的编辑不要重发。

在 WorkBuddy 5.13.2 桌面端可先用基础行情，或在图表设置中配置 FtShare Key。可试「用 Super K-Line 打开 600519 日线 60 根」。新图会尝试自动展开到原生右栏，未展开时可点图卡箭头。画线后以图表的渲染回执为准，等待确认时可查询状态。未声明 MCP Apps 的客户端提供行情、分析和巡检。

**主题与恢复：** WorkBuddy 5.13.2 会通知图表浅色或深色模式，图表按对应的内置色板显示。重启后若右栏没有打开，在原任务的「查看所有产物」中选原图，有效快照会恢复行情和画线。[桌面验收记录](https://github.com/FtShare-Lab/SuperKLine/blob/test/docs/workbuddy-acceptance.md)

WorkBuddy 切回任务后若只剩空白标签，点右栏「＋」打开新标签页，从列表重新选择对应图表（如 `reopen_chart`）。如果仍然空白或重启后找不到条目，在原任务里说「用 superkline 重新打开原图，保留画线」。插件通过 `reopen_chart` 恢复本机有效快照中的行情与已确认画线，不更新行情。需要原图引用，无法仅凭股票代码恢复。

返回原任务或重启后，若 WorkBuddy 重新加载原图，可凭原图引用恢复本地快照。快照为历史行情，含已确认的画线，不含 FtShare Key 和自选。新版快照在大小允许时为每个股票标签保留最近一次已确认绘图的撤销或重做。旧快照无法补回历史。若未自动显示，可先打开原任务右侧栏或点击原卡片箭头，要求读取原图核对标的、日期和画线。引用丢失或失效时需重新开图，不能按股票代码找回。默认在 `~/.cache/superkline-workbuddy/charts` 加密保存最多 64 张图，单图上限 8 MiB，保存后 7 天过期。用 `node scripts/run-workbuddy.mjs --config --inline` 可选择手动打开右栏，添加 `--no-restore` 可停用快照读写。更新连接后重连并新建任务。

**在图表设置中保存 FtShare Key**  默认勾选「跨对话共享，重启后保留」。点击「配置并测试」，通过后，本机同一系统用户下的 WorkBuddy 对话都可使用这份 Key 和账号额度。切换 WorkBuddy 账号不会自动隔离。取消勾选可仅在当前图表临时使用，不覆盖已保存的 Key。清除临时 Key 后会恢复使用共享配置。清除共享 Key 后，其他对话下次请求也会停用它。旧版临时 Key 不会自动迁移。

共享 Key 单独存放在 `~/.config/superkline-workbuddy/ftshare.json`，本地明文文件，macOS/Linux 目录权限 700、文件权限 600。请勿分享该文件。图表快照不包含 Key，`--no-restore` 仅控制快照。环境变量 `FTSHARE_API_KEY` 和通过 `node scripts/run-workbuddy.mjs --config --key-file /完整路径/ftshare.json` 明确指定的外部文件优先，图表设置不会更改它们。外部文件需为私有普通 JSON 文件，含整数 `version`（值为 1）和字符串 `api_key`。

### 运行环境与其他安装方式

支持 macOS、Linux 和原生 Windows。运行需要 **Python 3.11+**，已有 3.12／3.13 可直接使用；插件不会安装 Python 本体，首次会自动准备插件依赖，可能需要几分钟。独立 Web 和 Codex 还需 **Node.js 22.19+**，并满足宿主自身的版本要求。遇到问题见[安装排障](docs/installation-troubleshooting.md)。

DSH `0.3.0-rc.1` 用户请使用 `0.8.1` 或后续版本；`0.8.0` 会被宿主的版本声明检查拦截。见[兼容验证](docs/dsh-0.3-compatibility.md)。

<details>
<summary>独立 DSH Web 安装命令（不用于 Desktop）</summary>

```bash
dsh plugin --profile web add superkline
```

也可从 GitHub 安装：

```bash
dsh plugin --profile web add github:FtShare-Lab/SuperKLine
```

</details>

**组合包：** [FT 金融工作台](https://github.com/FTShare-Lab/dsh-plugin-fft-bundle?utm_source=dsh_kline&utm_medium=github&utm_campaign=ftshare-ecosystem)已集成本插件；使用组合包时，按其说明管理组件。

| 宿主 | 交互图表与手动绘图 | 自然语言绘图 | 行情与结构化分析 |
| --- | --- | --- | --- |
| DSH Desktop / Web | 支持 | 支持 | 支持 |
| Codex 桌面版 | 对话图卡和原生右栏 | 支持 | 支持 |
| Codex CLI | 不提供画布 | 不落图 | 支持 |
| WorkBuddy 桌面版 | 对话图卡和原生右栏 | 支持，按回执确认 | 支持 |

更多用法见[完整指南](docs/guide.md)。

## 数据与适用范围

- **行情来源：** 可在 [FtShare 官网免费申请 Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh)，也可点击图表顶部「FtShare」进入官网；在「设置 → FtShare 配置」注册／登录、获取 Key，再粘贴并测试连接。无 Key 时可尝试部分 A 股、港美股历史日 K 和指数备用行情，覆盖与可用性取决于公开源。
- **权限与周期：** 分钟线、新闻和公司资料取决于来源与权限。自动绘图、价格形态与九转当前使用已加载的 A／港／美股已收盘日线。
- **修改边界：** 绘图使用当前图真实 K 线。数据来源不明、结果过期或活动视图存在歧义时，会停止修改并说明原因；普通几何图形支持选中、拖动和撤销；价格形态、九转及计算序列保留其计算结构，不提供任意拖改锚点。
- **保存范围：** DSH 自选与分组跨对话保留。Codex 图表、自选及应用内临时 Key 保存在当前连接内存中，不继承 DSH 配置；绘图不保证跨服务重启恢复。

行情可能延迟。形态与计数用于研究和复盘，不保证交易收益。数据覆盖见[无 Key 支持范围](docs/anonymous-market-support.md)与[港美股免费日线](docs/free-foreign-daily.md)。

## 交流与反馈

**微信群：DSH 金融工作台插件讨论三群。** 交流 K-Line 绘图、金融工作台安装与使用体验；问题追踪和功能建议请提交 [GitHub Issues](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community)。

二维码提供方说明有效期至 **2026-12-21**，实际入群与有效期以微信提示为准。过期或无法入群时，请通过 Issues 提醒更新。点击二维码可查看原图。

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="DSH 金融工作台插件讨论三群微信群二维码" width="360"></a>

## 文档

| 主题 | 入口 |
| --- | --- |
| 安装、更新、Key、故障排查 | [完整指南](docs/guide.md) |
| 自动绘图流程与扩展 | [共享绘图骨架](docs/automatic-drawing.md) |
| 形态定义与真实样本 | [规则](docs/price-pattern-rules-v1.md) · [样本](docs/price-pattern-samples-v1.md) |
| 技术函数与进阶标注 | [函数与绘图范围](docs/chart-functions.md) |
| 宿主与数据源接入 | [面板嵌入](docs/embedding.md) · [数据适配](docs/provider-adaptation.md) |
| DSH 入口认证与旧版兼容 | [宿主认证说明](docs/host-route-authentication.md) |
| 官网入口与渠道统计 | [UTM 说明](docs/utm-attribution.md) |
| 版本与验收 | [更新日志](CHANGELOG.md) · [v0.7.1 发布说明](docs/release-notes-v0.7.1.md) · [验收记录](docs/release-acceptance-v0.7.1.md) |

[MIT License](LICENSE) · [前端来源](PROVENANCE.md) · [GitHub Releases](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

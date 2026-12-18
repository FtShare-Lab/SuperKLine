<img src="assets/superkline-market.png" alt="超级K线助手图标" width="64" height="64" />

# 超级K线助手 · Super K-Line

**免费行情数据，一句话让 AI 画出趋势通道。** 在 [DeepSeek Harness](#deepseek-harness-desktop推荐)、[Codex](#codex) 或 [WorkBuddy](#workbuddy-desktop插件市场) 里，边聊边看 K 线。想调整时，可以只移动一个点，也可以撤销上一步。

简体中文 · [English](README.en.md) · [安装](#安装) · [试试这五句话](#试试这五句话) · [三端对比](#三端对比) · [常见问题](#常见问题)

[![跨平台测试](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm 月下载量](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![最新发布](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

> 159509 画一下下降通道

[![左侧是 159509 的画线请求，右侧是纳指科技 ETF 景顺日 K 上的蓝色下降通道](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

*这次自动筛选没有找到合格通道。AI 从日 K 中选出三个锚点，用 45 根 K 线核对贴合度。左边是选点依据，右边是画出的通道。*

部分 A 股、港股、美股的历史日 K 和指数行情可免 Key 体验。免费覆盖依公开源与账号权限而定。需要其他周期或更多行情时，可[免费申请 FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh)。

## 安装

只需安装你正在使用的桌面版。已安装 `@ftshare-lab/dsh-kline` 或金融工作台组合包？请[从原入口升级](docs/superkline-migration.md)，避免重复安装。

### DeepSeek Harness Desktop（推荐）

确认有 Python 3.11+ 后，打开 **插件 → 添加插件**，输入 `superkline`。安装完成后点击 **立即启用**。

### Codex

准备好 Git、Node.js 22.19+ 和 Python 3.11+，在 **Codex → 这台电脑** 新建对话，发送下面这句话。

```text
请安装 superkline@ftshare。如果还没添加 ftshare 市场，先从 FtShare-Lab/SuperKLine 的 main 分支添加。
```

已添加市场的用户也可直接选 **Plugins → Super K-Line → Install**。[手动安装说明](docs/guide.md#在-codex-中使用)

### WorkBuddy Desktop（插件市场）

已手动配置 Super K-Line 连接器的用户，请先停用该连接器并保留配置。独立的 FtShare 行情连接器可以继续使用。

1. 打开 **专家·技能·连接器 → 技能 → 套件**，点 **＋**，粘贴以下地址并确认。

   ```text
   https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
   ```

2. 在 **ftshare** 市场找到 **superkline**，点 **安装**。

### 打开第一张图

安装后新建对话，发送下面的请求。

```text
用 Super K-Line 打开上证指数日 K。
```

首次启动可能需要几分钟。看到「上证指数」和日 K 蜡烛图就可以开始了。Codex 和 WorkBuddy 若未自动打开右栏，点击图卡上的展开箭头。

[配置与更新](docs/guide.md) · [安装排障](docs/installation-troubleshooting.md) · [其他安装方式](#其他安装方式)

## 试试这五句话

从第一句开始，每次发一条，观察同一张图怎样变化。

```text
用 Super K-Line 打开紫金矿业（601899）最近 60 根日 K，告诉我行情来源和最新交易日。
```

```text
在最近一个波段低点画一条水平线，命名为「支撑」，说说为什么选这里。
```

```text
保留「支撑」线，再找一条下降通道。符合条件才画，找不到就说说原因。
```

```text
只把「支撑」线改成蓝色。
```

```text
撤销刚才的改色。
```

## 自然语言绘图实测

**已有标注，接着画。** 这张卧龙电驱（600580）日 K 保留了蓝色六点折线，又加了一条橙色下降通道。左侧对话列出了锚点和越界的 K 线。W-X-Y 是这次绘图使用的标注。

[![卧龙电驱日 K 上的六点 W-X-Y 折线与下降通道，左侧为 Agent 的锚点说明](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

点选普通几何图形后，可以拖动锚点或输入价格。工具栏支持撤销和重做，一次画出的多个图形可以整组撤销。

## 支持哪些绘图

| 想做什么 | 可用工具 |
| --- | --- |
| 标价格、看趋势 | 水平线、趋势线、平行通道、箱体、斐波那契回撤 |
| 复盘价格形态 | ABC 波段、双顶与双底、头肩顶与头肩底、平台突破与失效 |
| 查看计数和指标 | 九转计数、均线、成交量、MACD、RSI、布林带等 |
| 给图表加说明 | 文字、箭头、带标签折线、价带 |

形态识别使用当前图表中已收盘的日 K，适用于 A 股、港股和美股。想先核对依据，可以说「先分析，暂时不要画」。[绘图面板](docs/images/superkline/draw.png) · [形态规则](docs/price-pattern-rules-v1.md) · [函数清单](docs/chart-functions.md)

## 大盘与主图对比

**上证指数和沪深 300，哪一个涨得更多？** 在「对比」里添加沪深 300，原来的 K 线和指标留在主图上。对比折线按共同交易日对齐，从同一起点计算累计涨跌幅。

[![上证指数与沪深 300 对比](docs/images/superkline/compare.png)](docs/images/superkline/compare.png)

## 自选巡检

在 DeepSeek Harness 选中自选分组，试试「列出这组股票的数据日期、MA60 和 RSI，保留当前图表」。每批最多巡检 50 个标的。使用 Codex 时，可以直接给出股票列表。

[自选分组](docs/images/superkline/watchlist.png) · [大盘概览](docs/images/superkline/market.png) · [日 K 与指标](docs/images/superkline/chart.png) · [绘图工作台](docs/images/superkline/workbench.png)

## 三端对比

| 宿主 | 在哪里看图 | 使用区别 |
| --- | --- | --- |
| DeepSeek Harness Desktop | 侧栏或工作台 | 自选分组跨对话保留。电脑未休眠且本地服务运行时可检查价格预警。 |
| Codex 桌面版 | 本机对话与右栏 | 在对话中修改图形。图表和自选保留在当前连接中。 |
| WorkBuddy 桌面版 | 先显示图卡，再请求右栏 | 回到原任务，可从「查看所有产物」重新打开已保存的图表。 |
| Codex CLI | 文本和结构化数据 | 支持分析和巡检，无交互画布。 |

## 常见问题

<details>
<summary>需要 FtShare Key 吗？</summary>

可以先用免 Key 日 K。分钟线、新闻和公司资料取决于数据源和账号权限。需要更多行情时，[免费申请 FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh)，在图表「设置 → 数据源」中配置并测试。请勿把 Key 发到对话里。

</details>

<details>
<summary>换对话、更新插件或换宿主，需要重新配置吗？</summary>

选择保存到本机后，同一系统用户和配置目录下的新对话、重启和插件更新可沿用原 Key。其他宿主可点「查看来源」，分别授权引用本机 Super K-Line 保存的配置。独立配置优先，撤销授权不会删除来源。

Codex 和 WorkBuddy 的本地配置是明文文件。共用系统用户可能共用账号额度。临时 Key 不会自动保存。[配置与撤销](docs/guide.md#已有-ftshare-key-如何复用)

</details>

<details>
<summary>图表没出现，或画线还在等待确认怎么办？</summary>

先回到原对话，展开原图。WorkBuddy 重启后可从「查看所有产物」重选图表，或说「重新打开原图，保留画线」。恢复的是历史快照。Codex 请使用「这台电脑」。

如果画线已提交，请说「查询刚才的绘图状态，不要重复画」。界面回执表示图表已报告渲染完成，仍需在图上核对实际位置。

</details>

行情可能延迟。形态与计数用于研究和复盘，不保证交易收益。数据覆盖见[无 Key 支持范围](docs/anonymous-market-support.md)与[港美股免费日线](docs/free-foreign-daily.md)。

## 其他安装方式

<details>
<summary>DeepSeek Harness · 对话安装与旧版升级</summary>

#### 让 Agent 安装（复制提示）

也可以把下面这段话复制到 DSH 对话，让 Agent 帮你安装：

```text
请在当前 DSH Desktop 安装并启用 npm 插件 superkline；已安装则更新，保留自选、分组和配置，不卸载。若已有旧包 @ftshare-lab/dsh-kline 或金融工作台组合包，先检查迁移或升级入口，避免重复安装。需要授权或重启时提示我。
```

Agent 需具备插件管理或终端权限；安装确认和重启按宿主提示完成。

**旧包用户：** 已安装 `@ftshare-lab/dsh-kline` 或金融工作台组合包的用户，请通过原条目或组合包更新，不要另装第二份。见[升级指引](docs/superkline-migration.md)。

安装后，点击右侧**蜡烛图按钮**，或发送「打开招商银行日 K」。也可从右侧工作台 **＋ → 超级K线助手** 打开，默认入口可在 **设置 → 图表界面** 调整。已经从宿主市场安装的用户可在 **插件市场 → 已安装** 查看更新。

</details>

<details>
<summary>Codex · 手动安装与右栏排障</summary>

安装 Node.js 22.19+ 和 Python 3.11+ 后，把这一行复制到终端。它会添加 FtShare 市场并从 `main` 安装正式插件。

```bash
codex plugin marketplace add FtShare-Lab/SuperKLine --ref main && codex plugin add superkline@ftshare
```

若已添加 FtShare 市场，可在 Codex 的 **Plugins** 中选择 **Super K-Line → Install**。也可将 `codex://plugins/install/superkline?marketplace=ftshare` 粘贴到浏览器地址栏，打开 Codex 的安装确认页。该地址依赖已添加的市场源。[Codex 安装链接说明](https://learn.chatgpt.com/docs/app/commands#plugin-install)

在 **Codex → 这台电脑** 开新对话，请求「打开招商银行日 K」。首次开图会自动请求右栏，展开后内嵌图卡会收起。若未展开，可点击图卡的展开箭头。自定义 MCP 可将 `FT_KLINE_CODEX_SURFACE` 设为 `panel` 启用自动请求，或使用 `inline` 保留手动展开。旧版 `ft-kline` 用户请先看[切换说明](docs/superkline-migration.md#codex-插件标识切换)，避免同时启用两份。

在 ChatGPT Work 中能 @ 插件但工具数为零时，请切换到本机 Codex 检查 MCP 工具目录。返回 `runtime_preparing` 时，等待依赖就绪后重试只读请求。绘图结果未知时先查状态。[上游反馈](https://github.com/openai/codex/issues/68527)

</details>

<details>
<summary>WorkBuddy · 导入已有行情与手动连接器</summary>

已有手动 SuperKLine 连接器时，先保留原配置并停用该连接器，避免加载两份。独立的 FtShare 行情连接器可以照常使用。若首次调用显示运行时正在准备，等它就绪再重试开图。若桌面没有提供可用的内置运行时，再按[安装排障](docs/installation-troubleshooting.md)补齐 Node.js 22.19+ 和 Python 3.11+。

普通开图时，WorkBuddy 技能优先使用同任务内匹配且足够新的行情，或通过宿主可用的已授权 FtShare MCP 查询。也可说「用刚才 FtShare 返回的日线画 Super K-Line，保留数据来源」。只导入匹配的行情快照，不复制凭据。技能本身不保证数据权限，图内刷新仍使用图表自己的数据源。

导入已有行情时，`analyze_kline_rows` 的 `time` 支持 Unix 秒，非分钟线也支持 `YYYY-MM-DD`（按东八区零点解析）。使用 `compact=true` 保留图表并返回根数、末收和来源，跳过未指定的指标与计算。

### WorkBuddy Desktop（本地自定义连接器）

使用包含 WorkBuddy 入口的源码目录或解压后的 FtShare MCP 插件 ZIP。请保留该目录。DeepSeek Harness 的 npm 包继续用于 Harness。先安装 Node.js 22.19+ 和 Python 3.11+，在目录中执行以下命令。

```bash
node scripts/run-workbuddy.mjs --bootstrap-runtime
node scripts/run-workbuddy.mjs --config
```

第一条命令在独立目录准备 Python 依赖。第二条仅输出本机 JSON，不修改设置。在 WorkBuddy 的「专家·技能·连接器 → 连接器 → 自定义连接器」中合并输出的 `mcpServers.superkline`，保留已有连接，确认本机路径后信任并启用。移动目录或更换 Node 后重新生成配置。连接超时时先检查第一条命令是否成功，再重连。显示 `runtime_preparing` 时等待准备完成，未知结果的编辑不要重发。

用 `node scripts/run-workbuddy.mjs --config --inline` 可选择手动展开右栏，添加 `--no-restore` 可停用快照读写。外部 Key 文件可用 `node scripts/run-workbuddy.mjs --config --key-file /完整路径/ftshare.json` 指定。仅使用私有普通 JSON 文件，包含整数 `version`（值为 1）和字符串 `api_key`。更新连接后重连并新建任务。[安装与更新](docs/guide.md#workbuddy)

</details>

<details>
<summary>运行环境与版本兼容</summary>

支持 macOS、Linux 和原生 Windows。运行需要 **Python 3.11+**，已有 3.12／3.13 可直接使用；插件不会安装 Python 本体，首次会自动准备插件依赖，可能需要几分钟。独立 Web 和 Codex 还需 **Node.js 22.19+**，并满足宿主自身的版本要求。遇到问题见[安装排障](docs/installation-troubleshooting.md)。

DSH `0.3.0-rc.1` 用户请使用 `0.8.1` 或后续版本；`0.8.0` 会被宿主的版本声明检查拦截。见[兼容验证](docs/dsh-0.3-compatibility.md)。

</details>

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

## 交流与反馈

**微信群：DSH 金融工作台插件讨论三群。** 交流 K-Line 绘图、金融工作台安装与使用体验；问题追踪和功能建议请提交 [GitHub Issues](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community)。

反馈问题时，可从「设置 → 反馈」预览诊断草稿。检查并移除私人信息后，再复制到 Issue。

<details>
<summary>展开微信群二维码</summary>

二维码提供方说明有效期至 **2026-12-21**，实际入群与有效期以微信提示为准。过期或无法入群时，请通过 Issues 提醒更新。点击二维码可查看原图。

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="DSH 金融工作台插件讨论三群微信群二维码" width="360"></a>

</details>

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
| 自选与版本 | [自选工作流](docs/watchlist-workflows.md) · [跨插件共享](docs/watchlist-sharing.md) · [更新日志](CHANGELOG.md) |

[MIT License](LICENSE) · [前端来源](PROVENANCE.md) · [GitHub Releases](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

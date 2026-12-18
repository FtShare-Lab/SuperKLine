<img src="assets/superkline-market.png" alt="超级K线助手图标" width="64" height="64" />

# 超级K线助手 · Super K-Line

[![跨平台测试](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm 月下载量](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![最新发布](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

简体中文 · [English](README.en.md) · [安装](#安装) · [绘图实测](#自然语言绘图实测) · [指南与反馈](#指南与反馈)

在 DeepSeek Harness、Codex 和 WorkBuddy 里，边聊边看 K 线。让 AI 对比走势、标出支撑位或画趋势通道，画完还能修改和撤销。

**免费行情数据**覆盖部分 A 股、港股、美股和指数。基础日 K 可免 Key 体验，具体范围取决于公开数据源和账号权限。

[![上证指数日 K 与指标](docs/images/superkline/chart.png)](docs/images/superkline/chart.png)

## 安装

### DeepSeek Harness Desktop

打开 **插件 → 添加插件**，输入 `superkline`，点击 **安装**。也可以直接对话安装。

```text
帮我安装 superkline 插件。
```

### Codex

在 **Codex → 这台电脑** 新建对话，发送下面这句话。

```text
帮我安装 superkline@ftshare。
```

如果提示找不到 `ftshare`，请先[添加 FtShare 市场](docs/guide.md#在-codex-中使用)。

### WorkBuddy Desktop（插件市场）

1. 在左侧打开 **专家·技能·连接器**，选择 **技能 → 套件**。
2. 点击市场列表右侧的 **＋**，粘贴下面的地址，确认添加 FtShare 市场。已有 `ftshare` 可跳到第 3 步。

   ```text
   https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
   ```

3. 选择 **ftshare**，找到 **superkline**，点击 **安装**。

## 打开第一张图

安装后新建对话，试试「用 Super K-Line 打开上证指数日 K，并显示行情来源。」

[![在 DSH Desktop 工作台标签中打开上证指数日 K](docs/images/superkline/workbench.png)](docs/images/superkline/workbench.png)

## 自然语言绘图实测

### 画一条下降通道

> 给 159509 画一条下降通道。

左侧是 AI 选择三个锚点的依据，右侧蓝线是画在日 K 上的通道。

[![左侧是 159509 的画线请求，右侧是纳指科技 ETF 景顺日 K 上的蓝色下降通道](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

### 在同一张图上叠加两种标注

卧龙电驱的日 K 图上，六个转折点连成 W-X-Y 折线，下降通道单独绘制。两组标注可以分别修改。

[![卧龙电驱日 K 上的六点 W-X-Y 折线与下降通道，左侧为 Agent 的锚点说明](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

## 对比走势与跟踪自选

| 同图对比 | 市场概览 |
| --- | --- |
| [![上证指数与沪深 300 对比](docs/images/superkline/compare.png)](docs/images/superkline/compare.png) | [![免 Key 模式的指数行情概览](docs/images/superkline/market.png)](docs/images/superkline/market.png) |
| 在上证指数日 K 上叠加沪深 300 走势。 | 查看主要指数的点位和涨跌幅。 |

### 自选巡检

在 DeepSeek Harness 里把关注的股票分组，再让 AI 批量检查，例如「看看我的自选股里，哪些今天放量了？」

[![DSH 自选分组与标的](docs/images/superkline/watchlist.png)](docs/images/superkline/watchlist.png)

## 指南与反馈

- [安装、更新和设置](docs/guide.md) · [运行环境与排障](docs/installation-troubleshooting.md)
- [自选与巡检](docs/watchlist-workflows.md) · [绘图示例](docs/drawing-examples.md) · [免 Key 行情范围](docs/anonymous-market-support.md)
- [免费申请 FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) · [反馈问题](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community)

[更新日志](CHANGELOG.md) · [MIT License](LICENSE) · [前端来源](PROVENANCE.md)

### 微信交流群

扫码加入「DSH 金融工作台插件讨论三群」。二维码有效期至 2026 年 12 月 21 日，以微信提示为准。

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="DSH 金融工作台插件讨论三群微信群二维码" width="360"></a>

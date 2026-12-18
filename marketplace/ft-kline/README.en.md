<img src="assets/superkline-market.png" alt="Super K-Line logo" width="64" height="64" />

# Super K-Line

[![Cross-platform tests](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm monthly downloads](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![Latest release](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

English · [简体中文](README.md) · [Install](#install) · [Drawing examples](#natural-language-drawing-in-action) · [Guides and feedback](#guides-and-feedback)

Explore candlestick charts in DeepSeek Harness, Codex, and WorkBuddy. Ask AI to compare stocks, mark support, or draw a trend channel. Edit or undo drawings as you go.

**Free market data** includes daily charts for selected mainland Chinese, Hong Kong, and US stocks and indices without an API key. Coverage depends on public sources and account access.

[![Shanghai Composite daily candles and indicators in Super K-Line](docs/images/superkline/en/chart.png)](docs/images/superkline/en/chart.png)

## Install

### DeepSeek Harness Desktop

Open **Plugins → Add plugin**, enter `superkline`, and select **Install**. You can also ask in chat.

```text
Install the superkline plugin for me.
```

### Codex

Start a local chat in **Codex → This computer** and send this request.

```text
Install superkline@ftshare for me.
```

If Codex cannot find `ftshare`, [add the FtShare marketplace](docs/guide.en.md#use-with-codex).

### WorkBuddy Desktop (plugin marketplace)

1. Open **Experts · Skills · Connectors** in the sidebar and select **Skills → Bundles**.
2. Select **+** beside the marketplace tabs, paste the URL below, and confirm. If you already see `ftshare`, skip to step 3.

   ```text
   https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
   ```

3. Select **ftshare**, find **superkline**, and click **Install**.

## Open your first chart

Start a new chat and ask “Open the Shanghai Composite daily chart in Super K-Line and show the data source.”

[![Super K-Line with the Shanghai Composite open in a DSH Desktop workspace tab](docs/images/superkline/en/workbench.png)](docs/images/superkline/en/workbench.png)

## Natural-language drawing in action

### Draw a descending channel

> Draw a descending channel for ETF 159509.

The chat explains how the agent chose three anchors. The blue lines show the resulting channel on the daily chart.

[![The request for 159509 on the left and the resulting blue channel on the ETF chart on the right](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

### Combine two drawings

This Wolong Electric chart shows a six-point W-X-Y polyline and a descending channel. You can edit each drawing separately.

[![Wolong Electric daily chart with a six-point W-X-Y polyline and a separate descending channel, alongside the agent’s explanation in Chinese](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

## Compare stocks and track your watchlist

| Chart comparison | Market overview |
| --- | --- |
| [![Shanghai Composite with a CSI 300 comparison line](docs/images/superkline/en/compare.png)](docs/images/superkline/en/compare.png) | [![Index overview with free data](docs/images/superkline/en/market.png)](docs/images/superkline/en/market.png) |
| Overlay the CSI 300 on the Shanghai Composite daily chart. | Check index levels and daily changes. |

### Watchlist scans

Group stocks in DeepSeek Harness and ask “Which stocks on my watchlist had unusually high volume today?”

[![DSH watchlist and group](docs/images/superkline/en/watchlist.png)](docs/images/superkline/en/watchlist.png)

## Guides and feedback

- [Installation, updates, and settings](docs/guide.en.md) · [Runtime requirements and troubleshooting](docs/installation-troubleshooting.en.md)
- [Watchlists and scans](docs/watchlist-workflows.md) · [Drawing examples](docs/drawing-examples.en.md) · [Market data without a key](docs/anonymous-market-support.md)
- [Get a free FtShare key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) · [Report an issue](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community)

[Changelog](CHANGELOG.md) · [MIT License](LICENSE) · [Frontend provenance](PROVENANCE.md)

### WeChat community

Scan to join the DSH financial workspace discussion group. The invitation expires on December 21, 2026, subject to WeChat availability.

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="WeChat invitation for DSH 金融工作台插件讨论三群" width="360"></a>

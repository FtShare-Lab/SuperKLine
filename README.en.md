<img src="assets/superkline-market.png" alt="Super K-Line logo" width="64" height="64" />

# Super K-Line

**Free market data.** View daily charts, compare stocks on one chart, and ask AI to draw support levels and trend lines you can edit or undo. Available in DeepSeek Harness, Codex, and WorkBuddy. Basic daily charts work without a key where public sources are available. Free coverage depends on those sources and account access.

English · [简体中文](README.md) · [Latest release](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

## Install

### Codex

Ask Codex: “Install `superkline@ftshare` for me.” If Codex can’t find the FtShare source, [add the FtShare marketplace](docs/guide.en.md#use-with-codex).

### DeepSeek Harness Desktop

Open **Plugins → Add plugin** and enter `superkline`. You can also ask your agent to install the `superkline` plugin.

### WorkBuddy Desktop (plugin marketplace)

You can ask WorkBuddy:

> Add https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip as a bundle marketplace, then install `superkline@ftshare`.

<details>
<summary>WorkBuddy couldn’t install it? See manual steps</summary>

Open **Skills → Bundles**. If **ftshare** is already listed, install `superkline` there. Otherwise, select **+** and paste this URL.

```text
https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
```

</details>

## Try it after installing

- “Open the Shanghai Composite daily chart and show the data source.”
- “Compare JPMorgan Chase and Bank of America over the past month.”
- “Mark recent support on this chart.”

[![Super K-Line daily chart](docs/images/superkline/chart.png)](docs/images/superkline/chart.png)

## Guides and feedback

- [Installation, updates, and settings](docs/guide.en.md) · [Runtime requirements and troubleshooting](docs/installation-troubleshooting.en.md)
- [Watchlists and scans](docs/watchlist-workflows.md) · [Drawing examples](docs/drawing-examples.en.md) · [Market data without a key](docs/anonymous-market-support.md)
- [Get a free FtShare key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) · [Report an issue](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community) · [WeChat group QR code](docs/images/wechat-community.jpg)

[Changelog](CHANGELOG.md) · [MIT License](LICENSE) · [Frontend provenance](PROVENANCE.md)

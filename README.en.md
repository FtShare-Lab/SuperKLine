<img src="assets/superkline-market.png" alt="Super K-Line logo" width="64" height="64" />

# Super K-Line

**Free market data.** Open daily charts, compare stocks, and ask AI to draw or undo in DeepSeek Harness, Codex, and WorkBuddy. You can try supported historical daily charts without a key. Free coverage depends on public sources and account access.

English · [简体中文](README.md) · [Latest release](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

## Install with AI

Send one line in your desktop app:

| App | Paste into chat |
| --- | --- |
| Codex | Install `superkline@ftshare` for me. |
| DeepSeek Harness | Install the `superkline` plugin for me. |
| WorkBuddy | Install `superkline` from the FtShare marketplace. |

In DeepSeek Harness, you can also enter `superkline` under **Plugins → Add plugin**. Once it’s installed, ask “Open the Shanghai Composite daily chart.”

<details>
<summary>Can’t find the plugin? See standard installation</summary>

### DeepSeek Harness Desktop

Open **Plugins → Add plugin**, enter `superkline`, then choose **Enable now**. For an older package or a workbench bundle, update through its existing entry. See the [migration guide](docs/superkline-migration.md).

### Codex

If Codex can’t find `superkline@ftshare`, ask it to add the FtShare-Lab/SuperKLine marketplace first, then install `superkline@ftshare`. If you already added the marketplace, you can also choose **Plugins → Super K-Line → Install**. [Manual setup](docs/guide.en.md#use-with-codex)

### WorkBuddy Desktop (plugin marketplace)

If you haven’t added FtShare, go to **Experts · Skills · Connectors → Skills → Bundles**. Select **+**, paste the URL, and install `superkline` from **ftshare**.

```text
https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/main.zip
```

The older Bundles page may show an S icon and the name `superkline`.

</details>

## Try it

- “Open the Shanghai Composite daily chart and show the data source.”
- “Compare JPMorgan Chase and Bank of America over the past month.”
- “Mark recent support on this chart, then undo the drawing.”

[![Super K-Line daily chart](docs/images/superkline/chart.png)](docs/images/superkline/chart.png)

## Guides and feedback

- [Installation, updates, and settings](docs/guide.en.md) · [Runtime requirements and troubleshooting](docs/installation-troubleshooting.en.md)
- [Watchlists and scans](docs/watchlist-workflows.md) · [Drawing examples](docs/drawing-examples.en.md) · [Market data without a key](docs/anonymous-market-support.md)
- [Get a free FtShare key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) · [Report an issue](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community) · [WeChat group QR code](docs/images/wechat-community.jpg)

[Changelog](CHANGELOG.md) · [MIT License](LICENSE) · [Frontend provenance](PROVENANCE.md)

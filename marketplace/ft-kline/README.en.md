<img src="assets/superkline-market.png" alt="Super K-Line logo" width="64" height="64" />

# Super K-Line

**Free market data and charts you can edit in chat.** Open a daily chart in [DeepSeek Harness](#deepseek-harness-desktop-recommended), [Codex](#codex), [FtAi Desktop](#ftai-desktop) or [WorkBuddy](#workbuddy-desktop-plugin-marketplace). Ask AI to draw a channel, adjust a single point or undo the last change.

[简体中文](README.md) · English · [Install](#install) · [Try five prompts](#try-five-prompts) · [Compare hosts](#compare-hosts) · [FAQ](#faq)

[![Cross-platform tests](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm monthly downloads](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![Latest release](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

> Draw a descending channel on the daily chart for 159509.

[![The request for 159509 on the left and the resulting blue channel on the ETF chart on the right](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

*In this example, the automatic scan found no qualifying channel. The agent then selected three points from the daily candles and checked the fit over 45 bars. The chat on the left explains the choice.*

Try selected mainland China, Hong Kong and US historical daily charts and index quotes without a key. Free coverage depends on public sources and account access. For more symbols or intervals, [get a free FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh&utm_content=github_readme_key).

For intraday review, choose **Custom**, enter a bar size such as 19 minutes, and set the start and end times.

**Review FtShare patterns.** On supported A-share charts, **K-line patterns** shows the selected FtShare snapshot on 15-minute candles, including any key points supplied for that date. Enable moving averages under **Indicators** to view them alongside the pattern. Switch to the 30-day or 1-year daily view to see its trading dates highlighted. Availability depends on account access and the fields supplied by FtShare. A snapshot with only a time range displays the range.

## Install

Already using `@ftshare-lab/dsh-kline` or FT Financial Workbench? [Update your existing installation](docs/superkline-migration.md#english).

### DeepSeek Harness Desktop (recommended)

```text
Install and enable the superkline plugin.
```

**Plugins → Add plugin** → enter `superkline` → **Enable now**.

### Codex

Open a local chat on **This computer**.

```text
Install superkline@ftshare on this computer, adding the FtShare-Lab/SuperKLine marketplace from main if needed.
```

With the [FtShare marketplace](docs/guide.en.md#use-with-codex) added, select **Plugins → Super K-Line → Install**.

### WorkBuddy Desktop (plugin marketplace)

1. Open **Skills → Bundles** in the sidebar and select **+** next to the marketplace tabs.
2. Paste this WorkBuddy-specific URL into **Marketplace source** and select **Submit**.

   ```text
   https://github.com/FtShare-Lab/SuperKLine/releases/download/v0.10.1/superkline-workbuddy-marketplace-v0.10.1.zip
   ```

3. Select **ftshare** and click **+** on the **superkline** card to install it. Start a new task and ask “Use Super K-Line to open the Shanghai Composite daily chart in the right panel.”

The first chart may take a few minutes while dependencies are installed. If a new task cannot find the chart tool, quit and reopen WorkBuddy, then try again.

### FtAi Desktop

Open the **plugin marketplace** in FtAi Desktop, search for **Super K-Line** (超级K线助手), and install it. In chat, ask “Open the daily chart for Kweichow Moutai.” Allow market data access when prompted to see the chart in the right panel.

### Open your first chart

Start a new chat and send this request.

```text
Open a daily chart of the Shanghai Composite with Super K-Line.
```

First launch may take a few minutes. If the side panel stays closed, click the expand arrow on the chart card.

[Setup and updates](docs/guide.en.md) · [Troubleshooting](docs/installation-troubleshooting.en.md) · [Other installation options](#other-installation-options)

## Try five prompts

Start with the first prompt, then make changes on the same chart. Each block is a separate message.

```text
Open 60 daily bars for 601899 in Super K-Line. Show the data source and the latest trading date.
```

```text
Mark the most recent swing low with a horizontal line named Support. Explain how you chose it.
```

```text
Add a descending channel if the candles support one. Keep the Support line. If no channel fits, explain why.
```

```text
Change only the Support line to blue.
```

```text
Undo the color change.
```

## Natural-language drawing in action

**Keep existing drawings as you work.** On this Wolong Electric chart (600580), the agent kept the six-point W-X-Y line and added a descending channel. The chat identifies the anchors and the candles outside the channel. W-X-Y is a label chosen for this example.

[![Wolong Electric daily chart with a six-point W-X-Y polyline and a separate descending channel, alongside the agent’s explanation in Chinese](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

Select a drawing to drag an anchor or edit its price. Use the toolbar to undo or redo. A batch of drawings can be undone together.

## Supported drawing tools

| Goal | Tools |
| --- | --- |
| Mark prices and trends | Horizontal lines, trend lines, parallel channels, ranges and Fibonacci retracements |
| Review a pattern | ABC swings, double tops and bottoms, head and shoulders, inverse head and shoulders, range breakouts and failures |
| Check timing and indicators | Nine Count, moving averages, volume, MACD, RSI, Bollinger Bands and more |
| Explain a chart | Text, arrows, labeled polylines and price bands |

Pattern detection uses completed daily bars for mainland Chinese, Hong Kong and US stocks loaded in the chart. Ask for the criteria before drawing if you want to check the evidence first. [Drawing panel](docs/images/superkline/en/draw.png) · [Pattern rules](docs/price-pattern-rules-v1.md) · [Supported functions](docs/chart-functions.md)

## Market overview and chart comparison

**How did the Shanghai Composite perform against the CSI 300?** Add the CSI 300 under **Compare**. The original candles stay in place. The line shows cumulative returns from a common starting point on shared trading dates.

[![Shanghai Composite with a CSI 300 comparison line](docs/images/superkline/en/compare.png)](docs/images/superkline/en/compare.png)

## Watchlist scans

In DeepSeek Harness, select a group and ask “Show the date, MA60 and RSI for each symbol in this group. Keep my chart open.” Scan up to 50 symbols per batch. In Codex, supply a list of symbols.

[Watchlist groups](docs/images/superkline/en/watchlist.png) · [Market overview](docs/images/superkline/en/market.png) · [Daily chart](docs/images/superkline/en/chart.png) · [Workbench](docs/images/superkline/en/workbench.png)

## Compare hosts

| Host | Where the chart opens | What to know |
| --- | --- | --- |
| DeepSeek Harness Desktop | Sidebar or workbench | Watchlist groups persist across chats. Alerts run while the local service is active and the computer is awake. |
| Codex Desktop | Local chat and right panel | Edit drawings in chat. Charts and watchlists belong to the current connection. |
| WorkBuddy Desktop | Chat card, then right panel | Reopen a saved chart from **View all artifacts** in the original task. |
| FtAi Desktop | Right panel | Uses the current FtAi account. Ask “Open the daily chart for Kweichow Moutai” or open the Shanghai Composite from the empty panel. |

## FAQ

<details>
<summary>Do I need a FtShare key?</summary>

In the chart, choose **Settings → Data source → Sign in with FtAi** and approve in your browser. An existing FtShare key takes priority. If secure storage is unavailable, sign-in lasts only until the plugin process exits.

Start with daily charts without a key. Minute bars, news and company data depend on the provider and account permissions. [Get a free FtShare key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh&utm_content=github_readme_key) and test it in **Settings → Data sources**. Keep keys out of chat.

</details>

<details>
<summary>Will my key work in a new chat or another host?</summary>

Save the key locally to reuse it across chats, restarts and updates under the same OS user and configuration directory. Each additional host needs your approval to reuse a local Super K-Line configuration. Its own key takes priority. Revoking access leaves the source intact.

Codex and WorkBuddy save local keys in plaintext. People sharing an OS account may share quota. Temporary keys stay temporary. [Manage access](docs/guide.en.md#reuse-an-ftshare-key)

</details>

<details>
<summary>What if the chart is missing or a drawing is pending?</summary>

Return to the original conversation and expand the chart. In WorkBuddy, select it under **View all artifacts** or ask “Reopen the original chart with my drawings.” This restores a historical snapshot. In Codex, use a local chat on this computer.

If a drawing is pending, ask “Check the last edit without drawing again.” A rendering receipt confirms that the chart reported completion. Check the placement on the chart.

</details>

Market data may be delayed. Patterns and counts support research and review, without guaranteed trading returns. See [key-less coverage](docs/anonymous-market-support.md) and [free Hong Kong/US daily sources](docs/free-foreign-daily.md).

## Other installation options

<details>
<summary>DeepSeek Harness · Chat installation and upgrades</summary>

#### Install with your AI agent (copy prompt)

Paste this into your DSH conversation:

```text
Install and enable the npm plugin superkline in this DSH Desktop. If already installed, update it without uninstalling; preserve watchlists, groups and settings. If the old @ftshare-lab/dsh-kline package or the financial-workbench bundle is present, check its migration or update entry first and avoid duplicate installations. Tell me when approval or a restart is needed.
```

The agent needs plugin-management or terminal access. Complete installation confirmations and restarts when the host requests them.

**Existing users:** If you use `@ftshare-lab/dsh-kline` or the financial-workbench bundle, update through its existing entry or bundle rather than adding a second copy. See the [upgrade guide](docs/superkline-migration.md).

After installation, click the **candlestick button** or ask “Open China Merchants Bank's daily chart.” The right sidebar's **+ → Super K-Line** also opens the chart. Choose your preferred entry under **Settings → Chart interface**. For a marketplace installation, check **Plugin Market → Installed** for updates.

</details>

<details>
<summary>Codex · Desktop setup and chart troubleshooting</summary>

If you already added the FtShare marketplace, open **Plugins** in Codex and choose **Super K-Line → Install**. You can also paste `codex://plugins/install/superkline?marketplace=ftshare` into your browser's address bar to open the Codex installation flow for the configured marketplace. [Codex install links](https://learn.chatgpt.com/docs/app/commands#plugin-install)

Start a new local Codex chat and ask “Open China Merchants Bank's daily chart.” The first chart requests the right panel automatically. When Codex opens the panel, the inline chart collapses. If the panel stays closed, use the chart card’s expand arrow. Custom MCP connections can set `FT_KLINE_CODEX_SURFACE` to `panel` for automatic requests or `inline` for manual expansion. If you still use `ft-kline`, follow the [migration notes](docs/superkline-migration.md#codex-plugin-id-transition) to keep a single active installation.

Drawing, editing and undo require an interactive chart in Codex Desktop. Codex CLI supports market data and analysis. Install `superkline` once. Its MCP server keeps the name `ft-kline` for compatibility.

If ChatGPT Work can mention the plugin but lists zero tools, check the local MCP catalog in Codex on this computer. On `runtime_preparing`, wait for setup and retry the read. Check the status of an uncertain edit before retrying. [Upstream report](https://github.com/openai/codex/issues/68527)

</details>

<details>
<summary>WorkBuddy · Import existing market data</summary>

If the runtime is preparing, wait for it to finish and retry opening the chart. If the desktop app has no usable bundled runtime, see [installation troubleshooting](docs/installation-troubleshooting.en.md) for Node.js 22.19+ and Python 3.11+.

WorkBuddy prefers matching fresh bars in the current task or a query through an authorized FtShare MCP when available. If only the skill appears, restart WorkBuddy and open a new task. For example, ask “Chart the previous FtShare daily bars in Super K-Line and preserve their source.” This imports a matching snapshot without copying credentials. A skill alone grants no data access. Chart refreshes use the chart’s own provider.

For imported candles, `analyze_kline_rows` accepts Unix seconds in `time`. Non-minute bars also accept `YYYY-MM-DD` at midnight UTC+08:00. Set `compact=true` to keep the chart, count, last close and source while skipping default indicators and metrics.

</details>

<details>
<summary>Runtime requirements</summary>

Supports macOS, Linux, and native Windows. **Python 3.11+** is required; an existing 3.12 or 3.13 installation works. The plugin installs its dependencies, not Python itself; first launch may take a few minutes. Standalone Web and Codex also need **Node.js 22.19+**, while the host's own requirements still apply. See [installation troubleshooting](docs/installation-troubleshooting.en.md).

For DSH `0.3.0-rc.1`, use `0.8.1` or later. The host blocks `0.8.0` because of its version declaration. See [compatibility validation](docs/dsh-0.3-compatibility.md).

</details>

<details>
<summary>Standalone DSH Web commands (not for Desktop)</summary>

```bash
dsh plugin --profile web add superkline
```

You can also install from GitHub:

```bash
dsh plugin --profile web add github:FtShare-Lab/SuperKLine
```

</details>

**Bundle:** [FT Financial Workbench](https://github.com/FTShare-Lab/dsh-plugin-fft-bundle?utm_source=dsh_kline&utm_medium=github&utm_campaign=ftshare-ecosystem) includes this plugin. Follow its component-management instructions if you use the bundle.

## Community and feedback

**WeChat group: DSH 金融工作台插件讨论三群** (Chinese-language). Discuss K-Line drawing and financial-workbench setup and usage. Track bugs and feature requests through [GitHub Issues](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community).

To report a problem, preview the draft under **Settings → Feedback**. Check it for private information before copying it into an issue.

Open **Settings → Join community** in the plugin to return here. Scan the code with WeChat.

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="WeChat invitation for DSH 金融工作台插件讨论三群" width="260"></a>

## Documentation

DSH, Codex, WorkBuddy and FtAi Desktop include channel tags on official FtShare data requests by default. Set `SUPERKLINE_GATEWAY_UTM=0` and restart the host to turn them off. Usage counting is on by default. Builds with a reporting endpoint automatically send daily totals by host, including feature counts, API access tiers and return flags. Aggregates are retained for 30 days. Set `SUPERKLINE_METRICS=local` for local counting or `SUPERKLINE_METRICS=off` to disable it, then restart the host.

| Topic | Link |
| --- | --- |
| Install, updates, keys, troubleshooting | [Complete guide](docs/guide.en.md) |
| Automatic drawing and extension | [Shared drawing architecture](docs/automatic-drawing.md) |
| Pattern definitions and real samples | [Rules](docs/price-pattern-rules-v1.md) · [Samples](docs/price-pattern-samples-v1.md) |
| Technical functions and advanced annotations | [Function and drawing coverage](docs/chart-functions.md) |
| Host and provider integration | [Embedding](docs/embedding.md) · [Provider adaptation](docs/provider-adaptation.md) |
| DSH route authentication and older hosts | [Host authentication](docs/host-route-authentication.md) |
| Website links and attribution | [UTM details](docs/utm-attribution.md) |
| Watchlists and releases | [Workflows](docs/watchlist-workflows.md) · [Sharing](docs/watchlist-sharing.md) · [Changelog](CHANGELOG.md) |

[MIT License](LICENSE) · [Frontend provenance](PROVENANCE.md) · [GitHub Releases](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

<img src="assets/superkline-market.png" alt="Super K-Line logo" width="64" height="64" />

# Super K-Line

Open daily charts with **free market data** in DeepSeek Harness, Codex or WorkBuddy. Compare stocks, ask AI to mark support or draw a trend channel, and edit or undo the drawing. You can also scan a list of symbols in one request.

Try selected mainland China, Hong Kong and US historical daily charts and index quotes without a key. Free coverage depends on public sources and account access. For more symbols or intervals, [get a free FtShare Key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh).

[简体中文](README.md) · English

[![Cross-platform tests](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml/badge.svg?branch=main)](https://github.com/FtShare-Lab/SuperKLine/actions/workflows/install.yml) [![npm](https://img.shields.io/npm/v/superkline?label=npm)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![npm monthly downloads](https://img.shields.io/npm/dm/superkline?label=downloads%2Fmonth)](https://www.npmjs.com/package/superkline?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![Latest release](https://img.shields.io/github/v/release/FtShare-Lab/SuperKLine?label=Release)](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen) [![MIT](https://img.shields.io/github/license/FtShare-Lab/SuperKLine)](LICENSE)

[Watchlist scans](#watchlist-scans) · [Drawing tools](#supported-drawing-tools) · [Agent drawing examples](#natural-language-drawing-in-action) · [Drawing workbench](#drawing-workbench-and-price-patterns) · [Market and comparison](#market-overview-and-chart-comparison) · [Install](#install) · [Community](#community-and-feedback) · [Documentation](#documentation)

**Install from npm as `superkline`; the npm and Release badges above show the latest published version.** Public market migration is pending rollout. Existing `@ftshare-lab/dsh-kline` users should keep their installation and wait for the migration offer, without adding a second copy. See the [upgrade procedure and test coverage](docs/superkline-migration.md#english).

| Desktop host | Quickest install |
| --- | --- |
| DeepSeek Harness | [Add `superkline` on the Plugins page](#deepseek-harness-desktop-recommended) |
| Codex | [Copy one command to add the FtShare marketplace and install](#codex) |
| WorkBuddy | [Add the remote test marketplace, then select Install](#workbuddy-desktop-plugin-marketplace) |

[![Shanghai Composite daily candles and indicators in Super K-Line](docs/images/superkline/en/chart.png)](docs/images/superkline/en/chart.png)

## Natural-language drawing in action

**“Draw a descending channel on 159509.”** The automatic search found no qualifying channel. The agent then chose three anchors from the daily candles, checked the fit across 45 bars, and drew the blue channel. The Chinese-language Desktop screenshot shows the request and its result side by side.

[![The request for 159509 on the left and the resulting blue channel on the ETF chart on the right](docs/images/superkline/agent-channel-159509.png)](docs/images/superkline/agent-channel-159509.png)

**Keep the W-X-Y labels and add a channel.** On Wolong Electric (600580), the blue six-point polyline stays in place alongside the orange descending channel. The conversation identifies the channel’s anchors and the candles that cross its boundaries. W-X-Y is a label on this drawing, not an automated Elliott-wave classification.

[![Wolong Electric daily chart with a six-point W-X-Y polyline and a separate descending channel, alongside the agent’s explanation in Chinese](docs/images/superkline/agent-wxy-wolong.png)](docs/images/superkline/agent-wxy-wolong.png)

Example requests:

```text
Draw ABC and a descending channel on the current daily chart; explain any tool without a qualifying candidate.
Change only point C of the selected ABC to 48, keeping its date and other anchors unchanged.
Undo that edit.
Open Wolong Electric's daily chart. Verify a recent ABC swing candidate and draw it if it qualifies.
Add a descending channel to the same chart, keeping the ABC labels.
Draw the newest qualifying double bottom and explain its current state.
Show Nine Count for the latest 30 closed daily bars.
Make “Key support” blue and move it to 30.8.
```

Ask for analysis to inspect a chart. Ask to draw when you want the agent to apply and verify a drawing. Specified anchors and candidate choices take priority.

## New in 0.8.0

**Delete drawings by ID.** Ask your agent to preview a deletion and list the target drawings. The preview reports how many would be removed. If any ID is missing, unknown, or belongs to a read-only drawing, the entire batch is rejected. A preview leaves the chart unchanged.

**Open the current chart in the workspace.** In the Desktop preview, select **Super K-Line** from the right sidebar’s new-tab menu. The current symbol, zoom and drawings stay with the chart. Switching away or closing the tab restores the previous classic sidebar state. Your default stays the same. [View the workspace screenshot at full resolution](docs/images/superkline/en/workbench.png).

Inspect a watchlist group as a dated MA/RSI table without changing the chart. Save drawing recipes, recalculate them on another symbol, and undo a box plus its two boundary levels as one group. DeepSeek Harness can monitor one-shot price alerts while its local service runs, even with the chart closed; exit or sleep stops checks. Sampled public quotes may miss brief touches. Codex shares inspection and template calculations; templates last for the current MCP session and background alerts are unavailable after App closure.

See [workflow and upgrade boundaries](docs/watchlist-workflows.md). See also the [0.8.0 release notes](docs/release-notes-v0.8.0.md#english).

## Settings and connections

On first use, DeepSeek Harness shows a Quick guide link in the sidebar. Open it when ready, or revisit the welcome page in Settings.

**Save once and reuse your FtShare Key.** Choose Review source when a chart finds a saved SuperKLine key, or open Settings → Data source. Confirm a local SuperKLine source to follow its saved key and future changes. Local overrides take precedence. Revoke in the receiving host without deleting the original. Third-party and Harness settings services are excluded.

**Save an independent FtShare key** (development build). In chart settings under Data source, keep local saving checked and select Configure and test. DeepSeek Harness, Codex and WorkBuddy save keys separately. New chats, restarts and plugin upgrades reuse the saved key under the same OS user and configuration directory. Switching accounts within a host does not isolate usage. Uncheck for temporary use. Existing temporary keys are never migrated automatically. Clear a saved key in its original host.

Codex stores a local plaintext file at `~/.config/superkline-codex/ftshare.json` (directory mode 700, file mode 600 on macOS/Linux). Environment, explicit file and temporary chart credentials take precedence. Keep keys out of chat.

Free market data coverage depends on public sources, endpoints and account access. See [v0.7.1 release notes](docs/release-notes-v0.7.1.md) and [Startup help](docs/installation-troubleshooting.en.md).

## Drawing interactions (since v0.6.12)

- **Multiple drawings:** request several tools in one sentence or select **Multiple** in the drawing panel, up to 8 per task. Qualifying results appear together; tools without a candidate are reported separately.
- **Selection and editing:** select ordinary geometry, drag an anchor, or enter a price under **Edit**. Natural-language requests can change just one named ABC point while preserving its object and other anchors.
- **Undo and redo:** use the toolbar, `⌘/Ctrl+Z`, or `⌘/Ctrl+Shift+Z`. A drawing batch is one history step. Prices, indicators, and viewport are preserved; the latest 40 steps remain in this page session and do not survive a refresh.
- **Dates and visibility:** tool results supply exchange-local dates, including US daylight-saving changes. DSH distinguishes time overlap from geometry inside, partly clipped, or outside the plot. Labels, occlusion, and actual pixels are not automatically verified.

DSH acceptance covered a qualifying four-point SLV ABC, a single-point edit and undo, plus QQQ multi-drawing and batch undo/redo. Codex shares the drawing rules and passed runtime and package checks; its App UI was not exercised in this round. See [release acceptance](docs/release-acceptance-v0.6.12.md).

## Watchlist scans

In DeepSeek Harness, ask to scan a watchlist group for MA and RSI without changing the chart. The model reads the watchlist, then calls read-only `scan_kline` in batches of up to 50 symbols. Repeated symbols are calculated once with input mappings retained; each result includes its data date, source, effective adjustment and any failure. Open a chart only for selected symbols. Codex also accepts an explicit symbol list for scanning.

Scans return technical measurements, without automatic buy rankings. Request detailed event histories only for selected symbols.

Tool text includes actual values. Long lists provide `result_pagination` with a `data_result_ref` and array path for `read_data_result`; reading another page does not fetch market data. Nine Count defaults to recent counts and completion events, with full marks available through pagination. Undo uses the original confirmed operation’s `history_session`, not the current view’s `context_ref`.

## Supported drawing tools

Chat and the chart panel use the same drawing capabilities. Automatic drawing uses the **latest closed daily bars already loaded in the current chart** and selects the newest qualifying candidate by default. You can also choose a candidate or specify dates and prices.

| Drawing tool | Automatic drawing | Manual anchors and natural-language control |
| --- | --- | --- |
| **Horizontal line** | Find recent high/low pivot price candidates | Specify a price or select a candle; use it as support, resistance, or a custom level |
| **Trend line** | Find a qualifying recent two-anchor move | Specify two times and prices; create or adjust the segment |
| **Parallel channel** | Find recent channel candidates | Select three anchors; adjust boundaries and the optional midpoint |
| **Range box** | Find recent ranges meeting boundary-contact and drift rules | Select the interval and upper/lower boundaries; edit the name, color, and fill |
| **Fibonacci retracement** | Find anchors from recent swings | Specify endpoints and ratios; edit or remove the group together |
| **ABC swing / wave labels** | Find 0/A/B/C swing candidates meeting geometric rules | Pick anchors or have the host verify them before drawing; revise a named point |
| **Double top** | Identify the structure and its subsequent state | Supply structural anchors, subject to the same recognition rules |
| **Double bottom** | Identify the structure and its subsequent state | Supply structural anchors, subject to the same recognition rules |
| **Head and shoulders top** | Identify shoulders, head, and neckline | Supply five structural anchors and validate the pattern |
| **Head and shoulders bottom** | Identify the inverse structure and neckline | Supply five structural anchors and validate the pattern |
| **Platform breakout / failure** | Freeze range boundaries and mark pending, confirmed, or failed breakouts | Use a range box for a manually chosen interval; states come from price analysis |
| **Nine Count** | Display upward/downward 1–9 counts and update with chart data | Counts are calculated from prices; adjust the display range and style |

**ABC candidates and labels are not a complete Elliott-wave recognizer.** Price patterns and Nine Count currently support closed daily bars for A-share, Hong Kong, and US stocks. When no candidate qualifies, the tool explains that instead of forcing a drawing.

### Indicators and additional annotations

- **Indicator panel:** SMA, EMA, VOL, MACD, KDJ, RSI, BOLL, ATR, and VWAP. Selected SMA/EMA/BOLL results can also be added as independent objects through the host.
- **Chat-driven annotations:** text, numbers, arrows, diamonds, and labeled polylines. Continue editing by object name or named point.
- **Advanced tool interfaces:** conditional price series, price bands, and conditional sticks. See [function and drawing coverage](docs/chart-functions.md) for inputs, display behavior, and limits.
- **Object management:** create, select, drag ordinary geometry anchors, rename, recolor, delete, undo, and redo; multiple objects can coexist on one chart. The 201 TA-Lib functions support queries and calculations; only implemented drawing and indicator families can be put on the chart.

## Drawing workbench and price patterns

[Open the drawing panel](docs/images/superkline/en/draw.png) → select a tool → **Draw now**. Choose **Multiple** to request several tools together. Use **Pick anchors manually** to select your own points and **Settings** to adjust parameters. Drawings appear directly, without a separate save step. Closing or collapsing the controls preserves them; **Clear** is inside the drawing panel.

### Range formation, breakout, and failure states

MSFT daily example: the range forms from August 28 to September 25, with an upward breakout confirmed on October 6. The chart shows its boundaries and actual confirmation date; subsequent prices do not enlarge the frozen range.

Double tops/bottoms and head-and-shoulders patterns likewise show necklines and candidate, confirmation, or failure states. Nine Count displays individual counts; it does not include a full DeMARK 13 Countdown. See [pattern rules](docs/price-pattern-rules-v1.md).

## Market overview and chart comparison

### Put comparison lines in the main candlestick chart

Search for stocks, indices, or ETFs and overlay their price-performance lines behind the main chart. The primary symbol retains its candles and indicators. Hide or remove comparison lines independently.

[![Shanghai Composite with a CSI 300 comparison line](docs/images/superkline/en/compare.png)](docs/images/superkline/en/compare.png)

*Lines use a common normalization baseline to compare cumulative percentage changes. They do not compare raw prices across symbols or calculate technical indicators for the comparison lines.*

### Market overview

Browse major A-share, Hong Kong, and US indices, sector rankings, and unusual-trading lists. Select a symbol to continue in its chart and research panels.

[![Index overview with free data](docs/images/superkline/en/market.png)](docs/images/superkline/en/market.png)

Market values reflect the local DSH Desktop session at capture time.

## Levels, review, and research

| Feature | What it does |
| --- | --- |
| **Support and resistance** | Analyze reference prices in Levels, add custom levels, and draw them on the current chart |
| **Interval review** | Inspect interval returns and drawdown alongside the chart |
| **News and company information** | Read symbol news, company information, and research panels, subject to source coverage and permissions |
| **Watchlists and groups** | Save, group, sort, import, and open symbols in batches; DSH retains these across conversations |

[![DSH watchlist and group](docs/images/superkline/en/watchlist.png)](docs/images/superkline/en/watchlist.png)

**Share watchlists with other plugins (0.8.2+):** The current source provides a read-only DeepSeek Harness service for trusted plugins in the same host. The local owner must enable it and may restrict groups. Codex watchlists remain connection-local. See the [integration guide](docs/watchlist-sharing.md).

## Install

### DeepSeek Harness Desktop (recommended)

Open **Plugins → Add plugin**, paste the npm package name below, and confirm the installation. Select **Enable now** after installation, and restart if prompted.

```text
superkline
```

#### Install with your AI agent (copy prompt)

Paste this into your DSH conversation:

```text
Install and enable the npm plugin superkline in this DSH Desktop. If already installed, update it without uninstalling; preserve watchlists, groups and settings. If the old @ftshare-lab/dsh-kline package or the financial-workbench bundle is present, check its migration or update entry first and avoid duplicate installations. Tell me when approval or a restart is needed.
```

The agent needs plugin-management or terminal access. Complete installation confirmations and restarts when the host requests them.

**Existing users:** If you use `@ftshare-lab/dsh-kline` or the financial-workbench bundle, update through its existing entry or bundle rather than adding a second copy. See the [upgrade guide](docs/superkline-migration.md).

After installation, click the **candlestick button** or ask “Open China Merchants Bank's daily chart.” The right sidebar's **+ → Super K-Line** also opens the chart. Choose your preferred entry under **Settings → Chart interface**. For a marketplace installation, check **Plugin Market → Installed** for updates.

[![Super K-Line with the Shanghai Composite open in a DSH Desktop workspace tab](docs/images/superkline/en/workbench.png)](docs/images/superkline/en/workbench.png)

### Codex

Install Node.js 22.19+ and Python 3.11+, then paste this line into a terminal. It adds the FtShare marketplace and installs the stable plugin from `main`.

```bash
codex plugin marketplace add FtShare-Lab/SuperKLine --ref main && codex plugin add superkline@ftshare
```

If you already added the FtShare marketplace, open **Plugins** in Codex and choose **Super K-Line → Install**. You can also paste `codex://plugins/install/superkline?marketplace=ftshare` into your browser's address bar to open the Codex installation flow for the configured marketplace. [Codex install links](https://learn.chatgpt.com/docs/app/commands#plugin-install)

**Ask your agent to install it:** Paste this into a Codex session with plugin-management access:

```text
Add the FtShare-Lab/SuperKLine plugin source (main branch) to this Codex and install superkline@ftshare. Update an existing installation; if it still uses ft-kline, follow the repository migration notes and enable only one copy. Preserve existing settings. Tell me when approval or a restart is needed.
```

Start a new local Codex chat and ask “Open China Merchants Bank's daily chart.” In stable 0.8.2, select the chart card's expand arrow to open the right panel. The `test` build requests the panel on the first chart and was verified to collapse the inline chart when Codex expands it. Custom MCP connections can set `FT_KLINE_CODEX_SURFACE` to `panel` for automatic requests or `inline` for manual expansion. If you still use `ft-kline`, follow the [migration notes](docs/superkline-migration.md#codex-plugin-id-transition) to keep a single active installation.

If ChatGPT Work can mention the plugin but lists zero tools, check the local MCP catalog in Codex on this computer. On `runtime_preparing`, wait for setup and retry the read. Check the status of an uncertain edit before retrying. [Upstream report](https://github.com/openai/codex/issues/68527)

### WorkBuddy Desktop (plugin marketplace)

**Install from the remote test marketplace.** WorkBuddy 5.13.2 on macOS can use its bundled Node.js and Python. Sign in to WorkBuddy first. The first chart needs an internet connection to prepare dependencies. You can try public quotes before configuring an FtShare key.

1. Open **Experts · Skills · Connectors → Skills → Bundles** and select **+** next to the marketplace tabs.
2. Paste the address below and submit. WorkBuddy downloads the ZIP.
3. Choose **ftshare → superkline → Install**. Start a new task and ask “Use SuperKLine to open the Shanghai Composite daily chart.”
4. The first chart loads in the conversation and folds to one line when it renders in the right sidebar. If WorkBuddy stays on the new tab page, select **Shanghai Composite · 000001.XSHG** under **Artifacts**. The stock name may appear as **上证指数**.

```text
https://github.com/FtShare-Lab/SuperKLine/archive/refs/heads/test.zip
```

If you already have a manual SuperKLine connector, keep its configuration and disable it before enabling the marketplace plugin. Keep any independent FtShare data connector enabled. If the runtime is preparing, wait for it to finish and retry opening the chart. If the desktop app has no usable bundled runtime, see [installation troubleshooting](docs/installation-troubleshooting.en.md) for Node.js 22.19+ and Python 3.11+.

Manage marketplace installations from WorkBuddy's Installed plugins page. Managed standalone installations can stage an update under **Settings → Version & updates** and load it on reconnect. [Installation sources and updates](docs/guide.en.md)

For imported candles, `analyze_kline_rows` accepts Unix seconds in `time`. Non-minute bars also accept `YYYY-MM-DD` at midnight UTC+08:00. Set `compact=true` to keep the chart, count, last close and source while skipping default indicators and metrics.

WorkBuddy prefers matching fresh bars in the current task or a query through an authorized FtShare MCP when available. If only the skill appears, restart WorkBuddy and open a new task. For example, ask “Chart the previous FtShare daily bars in Super K-Line and preserve their source.” This imports a matching snapshot without copying credentials. A skill alone grants no data access. Chart refreshes use the chart’s own provider.

### WorkBuddy Desktop (local custom connector)

Keep the source folder or extracted FtShare MCP ZIP containing the WorkBuddy launcher. The npm package is for DeepSeek Harness. Install Node.js 22.19+ and Python 3.11+, then run these commands in the folder.

```bash
node scripts/run-workbuddy.mjs --bootstrap-runtime
node scripts/run-workbuddy.mjs --config
```

The first command prepares an isolated Python environment. The second prints local JSON without changing settings. In WorkBuddy → Connectors → Custom connectors, merge the generated `mcpServers.superkline` entry, preserving other connections. Check the paths before trusting and enabling it. Regenerate after moving the folder or Node. For timeouts, verify preparation completed and reconnect. Wait for readiness on `runtime_preparing`. Never repeat an edit with an unknown outcome.

On WorkBuddy Desktop 5.13.2, start with basic quotes or configure an FtShare key in chart settings. Try “Open 60 daily bars for 600519 with Super K-Line.” New charts request the right panel automatically. You can also select the arrow on the inline chart. Check the chart receipt before confirming a drawing rendered. Clients without MCP Apps provide quotes, analysis and scans.

**Theme and recovery.** WorkBuddy 5.13.2 reports light or dark mode, and the chart selects its built-in palette for that mode. If the panel stays closed after restarting, select the original chart in **View all artifacts** in the original task. A valid snapshot restores the candles and drawings. [Desktop acceptance record](https://github.com/FtShare-Lab/SuperKLine/blob/test/docs/workbuddy-acceptance.md)

If a chart tab is blank after switching WorkBuddy tasks, click **+** in the right panel and select the chart entry (such as `reopen_chart`) from the new tab. If the panel stays blank or the entry is missing after a restart, ask in the original task, “Use superkline to reopen the original chart with my drawings.” With the original chart reference and a valid local snapshot, `reopen_chart` restores saved prices and confirmed drawings without refreshing quotes. A ticker alone cannot identify the chart.

When WorkBuddy reloads the original chart after a task switch or restart, its reference can restore historical candles and confirmed drawings. Reopen the task’s panel or use the original card’s arrows and check the symbol, dates and drawings. A missing or expired reference cannot be recovered by symbol. Encrypted snapshots in `~/.cache/superkline-workbuddy/charts` expire seven days after saving, with a limit of 64 charts and 8 MiB per chart. They exclude FtShare keys and watchlists. New snapshots retain one confirmed undo or redo per symbol when size permits. Older snapshots have no history. Use `node scripts/run-workbuddy.mjs --config --inline` to expand manually. Add `--no-restore` to disable snapshot reads and writes. Reconnect and start a new task.

**Save an FtShare Key in chart settings**  “Share across chats and keep after restart” is checked by default. After a successful connection test, WorkBuddy chats under the same OS user share this key and quota, including after switching WorkBuddy accounts. Uncheck to override the saved key for this chart only. Clearing a temporary override reactivates the saved key. Clearing the shared key takes effect on the next request in other chats. Old temporary keys are never migrated.

WorkBuddy stores the key separately in a local plaintext file at `~/.config/superkline-workbuddy/ftshare.json` (directory mode 700, file mode 600 on macOS/Linux). Keep this file private. Chart snapshots exclude the key and `--no-restore` applies only to snapshots. The environment variable `FTSHARE_API_KEY` and an external file selected with `node scripts/run-workbuddy.mjs --config --key-file /absolute/path/ftshare.json` take priority. Chart settings cannot change them. The external file must be a private regular JSON file with integer `version` set to 1 and a string `api_key`.

### Requirements and other installation methods

Supports macOS, Linux, and native Windows. **Python 3.11+** is required; an existing 3.12 or 3.13 installation works. The plugin installs its dependencies, not Python itself; first launch may take a few minutes. Standalone Web and Codex also need **Node.js 22.19+**, while the host's own requirements still apply. See [installation troubleshooting](docs/installation-troubleshooting.en.md).

For DSH `0.3.0-rc.1`, use `0.8.1` or later. The host blocks `0.8.0` because of its version declaration. See [compatibility validation](docs/dsh-0.3-compatibility.md).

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

| Host | Interactive chart and manual drawing | Chat-driven drawing | Quotes and structured analysis |
| --- | --- | --- | --- |
| DSH Desktop / Web | Yes | Yes | Yes |
| Codex Desktop | Inline chart card and native right panel | Yes | Yes |
| Codex CLI | No canvas | No chart writes | Yes |
| WorkBuddy Desktop | Inline chart card and native right panel | Yes, with rendering receipt | Yes |

See the [full guide](docs/guide.en.md) for more options.

## Data and scope

- **Sources:** [Get a free FtShare key](https://ftai.chat/api-keys?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh), or open the website from “FtShare” in the chart header. Under Settings → FtShare configuration, sign in or register, obtain a key, then paste it and test the connection. Without a key, selected A-share, Hong Kong, US, and index historical daily sources may be available; coverage depends on the public provider.
- **Permissions and periods:** minute bars, news, and company information depend on the source and permissions. Automatic drawing, patterns, and Nine Count currently use loaded, closed daily bars for A-share, Hong Kong, and US stocks.
- **Editing:** drawings use real candles in the current chart. Unknown sources, expired results, or ambiguous active views stop edits with an explanation. Ordinary geometry supports selection, dragging, and undo. Recognized patterns, Nine Count, and calculated series retain their computed structure and do not expose arbitrary anchor dragging.
- **Retention:** DSH watchlists and groups persist across conversations. Codex charts, watchlists, and temporary App keys remain in the current connection's memory and do not inherit DSH settings. Drawing recovery across service restarts is not guaranteed.

Market data may be delayed. Patterns and counts support research and review, without guaranteed trading returns. See [key-less coverage](docs/anonymous-market-support.md) and [free Hong Kong/US daily sources](docs/free-foreign-daily.md).

## Community and feedback

**WeChat group: DSH 金融工作台插件讨论三群** (Chinese-language). Discuss K-Line drawing and financial-workbench setup and usage. Track bugs and feature requests through [GitHub Issues](https://github.com/FtShare-Lab/SuperKLine/issues?utm_source=dsh_kline&utm_medium=github&utm_campaign=community).

According to the contributor, this invitation is valid until **2026-12-21**; WeChat's prompt takes precedence. If it expires or joining fails, request an updated code through Issues. Click the image for its original resolution.

<a href="docs/images/wechat-community.jpg"><img src="docs/images/wechat-community.jpg" alt="WeChat invitation for DSH 金融工作台插件讨论三群" width="360"></a>

## Documentation

| Topic | Link |
| --- | --- |
| Install, updates, keys, troubleshooting | [Complete guide](docs/guide.en.md) |
| Automatic drawing and extension | [Shared drawing architecture](docs/automatic-drawing.md) |
| Pattern definitions and real samples | [Rules](docs/price-pattern-rules-v1.md) · [Samples](docs/price-pattern-samples-v1.md) |
| Technical functions and advanced annotations | [Function and drawing coverage](docs/chart-functions.md) |
| Host and provider integration | [Embedding](docs/embedding.md) · [Provider adaptation](docs/provider-adaptation.md) |
| DSH route authentication and older hosts | [Host authentication](docs/host-route-authentication.md) |
| Website links and attribution | [UTM details](docs/utm-attribution.md) |
| Releases and acceptance | [Changelog](CHANGELOG.md) · [v0.7.1 release notes](docs/release-notes-v0.7.1.md) · [Acceptance](docs/release-acceptance-v0.7.1.md) |

[MIT License](LICENSE) · [Frontend provenance](PROVENANCE.md) · [GitHub Releases](https://github.com/FtShare-Lab/SuperKLine/releases/latest?utm_source=dsh_kline&utm_medium=github&utm_campaign=evergreen)

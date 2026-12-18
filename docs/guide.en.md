# Installation, usage and maintenance

[Back to overview](../README.en.md)

[WorkBuddy](#workbuddy) · [Codex](#use-with-codex) · [DSH](#get-started-with-dsh) · [Charts](#using-the-chart) · [Sources](#quotes-and-data-sources) · [FAQ](#frequently-asked-questions) · [Development](#for-ai-and-developers)

## WorkBuddy

[Installation](../README.en.md#workbuddy-desktop-plugin-marketplace) starts by adding the remote ZIP marketplace from the `main` branch in WorkBuddy's Bundles tab. Then choose **ftshare → superkline → Install**. If you already have a custom connector, keep its configuration and disable it before enabling the marketplace plugin.

- **Use existing data access.** Ask WorkBuddy to chart recent daily candles from FtShare and draw support. WorkBuddy can import candles from an authorized FtShare MCP connection without sharing its credentials. The imported chart is a snapshot. Refresh uses the plugin’s own provider, which may still show “Not tested”.
- **Save a Key once.** For direct access, save the Key in SuperKLine in one host. Other hosts can detect that local setup when a chart opens. Select Review source and confirm in each receiving host. The account quota is shared. Revoke under Settings → Data source. Discovery excludes temporary keys and third-party configurations.
- **Keep chatting while you draw.** The chart loads in the conversation and requests the right panel. Once the panel renders, the chat card folds to a single line. Click the arrow if needed. If the panel is blank or the tab stays closed after restarting, select the chart in **View all artifacts** in the original task. A valid snapshot restores the candles and confirmed drawings.
- **Theme.** WorkBuddy 5.13.2 reports light or dark mode, and Super K-Line uses its corresponding built-in palette. You can also pick a theme in chart settings.
- **Updates.** Open Settings → Version and updates. For a marketplace install, use WorkBuddy’s Installed plugins page. Settings links to the host’s update guide. For a managed standalone install, click Upgrade once, reconnect, and check the running version.
- **Feedback.** Open Settings → Feedback → Preview diagnostic draft. Fill in the steps, expected result and actual result. Review and copy the draft before posting on GitHub. The draft includes only host and plugin versions, installation source and release check status.

### Manual connector installation

If marketplace installation is unavailable, keep a copy of the unpacked FtShare MCP ZIP in a permanent directory. With Node.js 22.19+ and Python 3.11+ available, run these commands in that directory.

```sh
node scripts/run-workbuddy.mjs --bootstrap-runtime
node scripts/run-workbuddy.mjs --config
```

In WorkBuddy, open **Experts · Skills · Connectors → Connectors → Custom connectors**. Add the printed `mcpServers.superkline` entry, preserve your other connectors, and review the local path before enabling it. If the runtime is preparing, wait before retrying a chart request.

### In-app updates for standalone installs

For a custom WorkBuddy or Codex MCP connection, extract a published MCP ZIP that includes the updater and run this from the extracted directory.

```sh
python3 -m codex_runtime.managed_update install --host workbuddy
```

For a Codex custom connection, use `--host codex`. Replace the existing custom connection’s launch configuration with the output and keep your settings. Continue using the original marketplace for marketplace installs. Manually extracted folders remain unmanaged.

Upgrade downloads the stable GitHub release, verifies the SHA‑256 published for the same ZIP and stages it after a startup check. Reconnect to run the new version. Failed checks leave the current release active. If runtime initialization fails after reconnecting, the updater selects the previous version for the next reconnect. Keys, watchlists, drawings and host settings live outside the version directory.

## Use with Codex

The plugin displays as **Super K-Line**. The installation ID is `superkline` in the **FtShare** marketplace (`ftshare`). The GitHub steps below require a source containing the new identity; pinned old tags and published ZIPs retain their original identity. Existing users should first read the [migration notes](superkline-migration.md#codex-plugin-id-transition). No ZIP download or source build is required. This is a project-maintained marketplace, not a listing in OpenAI's official public plugin directory.

### Install and verify

1. Install Git, Node.js **22.19+**, Python **3.11+**, and a Codex client supporting plugins. Enable Python Launcher on Windows; Git Bash and WSL are unnecessary.
2. Paste this line into a terminal to add the public marketplace from `main` and install the plugin.

```bash
codex plugin marketplace add FtShare-Lab/SuperKLine --ref main && codex plugin add superkline@ftshare
```

3. Reopen Codex and ask for a daily chart and its data source. During first-time preparation, ask to check Super K-Line runtime status. Desktop users can expand the chart card, search symbols and use the drawing workbench; CLI returns data and analysis.

After adding the source, select **FtShare → Super K-Line** in the desktop Plugins page or use the [Codex install address in the README](../README.en.md#codex). Inspect the source and available plugins with these commands.

```bash
codex plugin marketplace list
codex plugin list --marketplace ftshare --available --json
```

### Updates and migration

Refresh the existing source, install its current plugin version, then reopen Codex:

```bash
codex plugin marketplace upgrade ftshare
codex plugin add superkline@ftshare
```

If you previously installed `ft-kline@ftshare`, `ft-kline@ftshare-local`, or the ZIP-based `superkline@ftshare-local`, disable that installation in the Plugins page before enabling `superkline@ftshare`, so two sources do not expose duplicate tools. See the [migration notes](superkline-migration.md#codex-plugin-id-transition) for the identity change and pinned old tags. The GitHub source needs access to GitHub; first launch also downloads Python dependencies.

### Install a fixed release ZIP

To stay on a fixed release, download `ft-kline-v0.8.2.zip` and its SHA-256 from the [v0.8.2 release](https://github.com/FtShare-Lab/SuperKLine/releases/tag/v0.8.2), verify the hash, and extract to a permanent folder. Replace the quoted path below with that absolute folder path:

```bash
codex plugin marketplace add "/absolute/path/ft-kline-v0.8.2"
codex plugin add ft-kline@ftshare-local
```

Reopen Codex to use it. The ZIP source is `ftshare-local`, separate from the public GitHub source `ftshare`. DSH retains its `dsh-kline-v0.8.2.tgz` package and the installation method below.

### First launch and runtime modes

First use finds Python and installs dependencies automatically, which can take several minutes. The Node entry completes the handshake and exposes the **complete catalog on the first tools/list**, plus preloadable chart resources. It does not depend on catalog-change notifications. Check `ft_kline_runtime_status` while preparing. Ordinary calls wait briefly, then return `runtime_preparing` if necessary; rejected edits never execute later. Once ready, retry the original request without refreshing tools or reopening the chat. Logs are in `~/.cache/ft-kline/bootstrap.log` or `%LOCALAPPDATA%\ft-kline\bootstrap.log` on Windows.

Restart Codex once after upgrading from v0.6.1 to replace its previous status-only startup snapshot. Then request a daily chart directly. Runtime readiness, data delivery and a visibly rendered native chart are separate acceptance checks; a fallback visualization does not satisfy native-plugin acceptance.

Default `auto` mode checks the host's declared MCP Apps HTML capability. Supporting hosts get interactive charts and guarded edits; other hosts, including CLI, get structured data and analysis without chart resources or drawing writes. Advanced integrations can explicitly set `FT_KLINE_CLIENT=desktop` or `cli`.

Chart edits follow `get_chart_context → prepare_chart_edit → apply_chart_edit → get_chart_edit_status`. Server commits, UI receipts and visual verification remain separate.

### Reuse an FtShare key

Use “FtShare” in the chart header to open the website. Open Quick guide in the sidebar and choose “Register for free / Sign in”, then get a key from API Key management. Existing users can choose “Have a key? Configure”, paste their key, and test the connection. You can also try basic key-less daily charts first. Free market data coverage depends on the endpoint and account access. Signing in to the website does not automatically authenticate the plugin.

Symbol discovery and quote access are separate. v0.6.7 adds a keyless Tencent HK/US daily fallback: HK supports unadjusted, forward and backward adjustment; US supports unadjusted and forward adjustment. Volumes remain historical session shares. Public-source coverage is bounded; see the [data contract](free-foreign-daily.md). See the [key-less capability and evaluation notes](anonymous-market-support.md); fixed release archives retain their release's behavior.

Credential priority is: **plugin-process `FTSHARE_API_KEY` → explicitly configured `FTSHARE_API_KEY_FILE` → temporary App-session key → saved Codex key**. An export in an unrelated terminal is not automatically visible to the desktop app.

Local saving is checked by default. Codex stores the verified key in `~/.config/superkline-codex/ftshare.json` as plaintext under the current OS user. Chats, restarts and upgrades reuse it until cleared in settings.

A temporary key is tested in the current chart. Pass that chart's `context_ref` to `analyze_kline` to use it. Standalone `data_source_status` and `fetch_candles` use plugin-level credentials. If they report no key, check the original chart's **Settings → Data source** for its temporary key status.

The explicitly selected file is reread before provider requests and is never modified or deleted by the plugin. Use JSON `{"version":1,"api_key":"your key"}`. macOS/Linux require owner-only permissions (`chmod 600`); symbolic links are rejected. Status reports only `environment`, `external_file`, `session`, `codex_store` or `none`, never the key or path. Codex does not discover DSH credentials or scan `.env`, shell profiles, keychains or other apps; sharing a file requires explicitly configuring its path.

Without a key, supported A-share, HK and US daily-history and index fallbacks remain available. Chart state, results, watchlists and temporary App keys stay in connection memory until the last view closes, disconnect, or 30 idle minutes. User-managed environment/file credentials are not deleted when a chart closes. DSH persistent watchlists are not inherited.

For v0.6.12, see [release notes](release-notes-v0.6.12.md), [acceptance](release-acceptance-v0.6.12.md), and [npm preparation](npm-release.md).

See the [v0.8.2 release notes](release-notes-v0.8.2.md) and [acceptance checklist](release-acceptance-v0.8.2.md) for verification and remaining manual desktop checks.

## Get started with DSH

v0.6.5 adds an optional chart-panel mounting interface for host developers, with external symbol and theme updates. Canvas and paper-trading panels require host integration; see the [embedding contract](embedding.md).

### 1. Install and enable

On Desktop, open **Plugins → Add plugin**, enter `superkline`, install and enable it. You can also [use the installation prompt in the README](../README.en.md#install). Existing old-package or bundle users should update through their original entry and avoid adding a second copy; see the [migration guide](superkline-migration.md).

This command applies only to standalone DSH Web:

```bash
dsh plugin --profile web add superkline
```

The first launch finds an available Python 3.11+ installation and prepares the plugin dependencies. Later, update from the marketplace or Settings when a new version is available.

The plugin supports macOS, Linux, and native Windows. Desktop users can use their existing app; standalone Web users need a DSH Web host. Both need Python 3.11 or newer. On Windows, use the [python.org installer](https://www.python.org/downloads/windows/) with the Python Launcher enabled. Git Bash and WSL are not required. First-launch details are stored in `dsh_kline/bootstrap.log` under the user cache directory; the Windows default is `%LOCALAPPDATA%\dsh_kline\bootstrap.log`.

[![Settings and product name in the development build](images/superkline/en/settings.png)](images/superkline/en/settings.png)

### 2. Choose either entry point

**Ask AI** in a conversation, for example:

- `Show the K-line chart for Zijin Mining and its trend over the last month`
- `Show Tencent's daily chart and mark support and resistance`
- `Analyze NVIDIA's volume, MACD, and RSI over the past month`
- `What recent news and fundamentals should I know about this company?`
- `Draw a blue level at 1300 on the current chart, then change that object to green`
- `Propose three anchors for a descending channel; explain the deviation and wait for my confirmation`
- `Screen my watchlist for ABC candidates; verify one symbol's 0/A/B/C pivots on its daily chart before drawing, and tell me whether C is confirmed`

**Open the workspace directly**: click the candlestick button on the right, or choose **Super K-Line** from the `+` menu where workspace Tabs are available. Search by name or ticker; exchange suffixes are not required.

Select the candlestick button to [open the sidebar](images/superkline/sidebar-closed.png). Select it again to [close the sidebar](images/superkline/sidebar-open.png).

Both entry points can operate on the same new drawing objects in the active chart. In the chart toolbar, **Draw** opens the drawing workbench: choose a tool to draw the latest eligible candidate, or pick candles and enter parameters manually. Drawings appear directly and remain when the controls close. Conversations retain separate chart states; watchlists remain user-level data.

Manual drawings and chart preferences are saved locally for each workspace. DSH Desktop uses its own app storage. DSH Web uses the storage for the current site in your browser. Open **Settings → Overview & guide → Data & backup** to export watchlists, manual price levels and chart preferences. The export excludes drawings created by the drawing workbench or an AI agent.

## Using the chart

1. Search for a company or ticker at the top.
2. Pick a time range and candle timeframe. Intraday availability depends on the market and data entitlement.
3. Enable the indicators you need, then pan, zoom, or use the crosshair for detail.
4. Select **Levels** for support and resistance. Under **Draw**, choose a tool for an automatic recent candidate or use **Pick anchors manually**. Drawings appear directly; closing the panel preserves them. Use **Clear** inside Draw to remove them.
5. Click two candles in sequence to review return, range, drawdown, and trading activity for that interval.
6. Select the star beside a symbol to add it to a watchlist.
7. Under **Compare**, search for stocks, indices, or ETFs, or use an index shortcut to add lines to the main chart.

In **Settings → Chart interface**, choose Classic sidebar or Workspace tab and set whether to open the chart after analysis. Select **Save and reload** to apply. The refresh button beside the settings gear updates the current page’s data.

Select **Super K-Line** in the side workspace to open the current chart. This also works with the classic sidebar as your default. Closing or switching away from the tab restores the previous sidebar state.

[View the chart interface settings in DSH Desktop](images/superkline/en/interface.png)

### Sidebar compatibility

Newer DeepSeek Harness versions provide native right-sidebar tabs: **Better Sidebar is not required**. Choose **Workspace tab** in **Settings → Chart interface**; the classic K sidebar remains the default. Older hosts may use a compatible Better Sidebar integration, sharing the same chart content. Native auto-open was tested on DSH 0.2.1-rc.5, a prerelease host; this does not establish compatibility with every host version.

## Quotes and data sources

FtShare is the default optional source. After you configure an API key, the plugin exposes the quote, intraday, news, and company-data capabilities available to your account. Availability differs by market and plan.

Only unadjusted (`none`) single-session one-minute requests for regular A-share stocks prefer FtShare's raw realtime feed. Forward/backward requests (including qfq/hfq) use history with the matching `adjust_kind`; failure never silently falls back to raw realtime rows. Indices, ETFs and multi-session history retain their applicable endpoints. Full-session returns and adjustment-isolated caching are unchanged; routing is not independent verification of vendor-adjusted prices.
Explicit source minute size survives ingestion, local redraw and workspace state. Missing/invalid metadata stays unknown; it is not inferred from timestamp spacing, UI labels or the previous symbol. Unconfirmed sources still cannot authorize guarded drawing.

The plugin reuses FtShare credentials in this order: an `FTSHARE_API_KEY` already injected into the current DSH service, an explicitly configured `FTSHARE_API_KEY_FILE`, a Key saved in the DSH FtShare settings, and a local credential previously saved by this plugin. If the key is already available to the process that starts DSH, it is used automatically. Installing the FtShare SDK alone, or storing a key in another app's private configuration, is not enough for the plugin to read it.

When the DSH FtShare settings plugin is installed, the host publishes its Key to the MCP server, which re-reads it before every request — so adding, rotating, or clearing the Key in the settings page needs no dsh restart. That Key belongs to the settings page; this plugin never displays or clears it.

For safety, the plugin never scans `.env` files, shell configuration, keychains, or other apps' configuration files, and never displays a key or path. **Settings → Data source** identifies the active source; use **Manage FtShare configuration** to paste and test a replacement key, either for the current session or saved locally for future launches.

Theme and language follow the DSH host by default. **Settings → Theme/Language** also offers manual choices and a way back to **Follow host (default)**.

[FtShare's free-plan endpoints](https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3?utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh) still require a registered API key. Without a key, some historical daily A-share bars can use BaoStock, HK/US daily bars can use Tencent, and selected broad-market indices have separate free fallbacks. Intraday bars, news and other capabilities still depend on source coverage and permissions. Existing valid OHLCV data, including rows supplied by the host, can still drive local indicators and drawing. The UI reports the applicable source or error when data is rate-limited, unavailable, or outside the account's entitlement.

## Frequently asked questions

**Why is an intraday chart unavailable?**
Intraday access depends on the symbol's market, your account plan, and the source's currently supported coverage. Test the connection in Data source first. Daily, weekly, and monthly views do not require the intraday entitlement, but individual-stock candles still need a working data source; FtShare's free plan requires an API key too.

**What if the first launch fails on Windows?**

Inspect `%LOCALAPPDATA%\dsh_kline\bootstrap.log`. From v0.6.4, dependency upgrades reuse a working venv; rebuilding also tries its recorded base interpreter and Desktop's bundled standard Python. Trimmed distributions lacking venv/ensurepip still need a standard Python 3.11+ installation. Check `py -3.11 --version` (newer versions work), or set `DSH_KLINE_PYTHON` to the full `python.exe` path before starting DSH. Correcting the configuration invalidates the old retry delay. Nested bundles no longer need a profile-root K-line package, but bundles pinning an older plugin must update it. DSH installation and Windows sandbox issues remain host-level concerns.

**Why do two conversations show different charts?**
This is intentional: each chart belongs to its conversation, so an analysis in one conversation cannot replace another's chart. Search or start a new analysis in the other conversation when needed.

**Why can data differ slightly from another platform?**
Quotes can be delayed and may differ with adjustment policy, exchange conventions, market-close state, and upstream services. Use appropriately licensed feeds for commercial, high-frequency, or latency-sensitive work.

## For AI and developers

### Drawing through chat and the workbench

On a source-checked current chart, the host can interpret a request and use the plugin's calculate → prepare → apply → verify flow. The workbench exposes the same protected objects for automatic candidates, manual anchors, direct drawing, and editing. Selected families are horizontal levels, two-anchor trend segments, three-anchor finite parallel channels, rectangular ranges, two-anchor Fibonacci retracements, manually supplied or host-proposed-and-checked ABC anchors, double tops/bottoms, head-and-shoulders patterns, platform states, basic nine-count groups, and standalone SMA/EMA lines or BOLL three-line bands. Names, four colors, channel midlines, and rectangle fills are supported. The plugin draws ABC labels; **it does not automatically recognize Elliott waves**, and candidates are not definitive conclusions.

Try “draw a blue level at 31.2 called support”, “move support to 30.8; leave everything else”,
or “propose a descending channel with three anchors and explain deviations; wait for approval”.

The host interprets language, analyzes candles and selects anchors. The plugin observes,
measures, executes and reports; it does not embed another AI or replay predefined drawing skills.
Explicit parameters may execute directly; proposal-first requests must wait for approval.
Host explanations and professional anchor selection can be wrong and require user judgement.

Foundation scope and limitations:

- Daily/weekly paths are the main acceptance scope. Anchors must match actual loaded bars.
  The plugin does not guess missing dates, snap anchors or fetch extra candles to repair edits.
- Trend segments and channels are finite, with no automatic extension or logarithmic geometry.
  Channels and rectangles retain their creation interval.
- Guarded edits target stable IDs without resetting candles, indicators or the viewport.
  Manual drawings, automatic annotations and AI objects remain separate.
- Confirmed drawings can restore and be edited after browser refresh within the same host run.
  Conversations are isolated. Returning to a conversation restores its last confirmed drawing
  checkpoint, **not necessarily its last manually selected interval, range or viewport**.
- Workbench point selection and form editing are supported; AI mouse dragging, undo, cross-process old-chart editing and complete automatic failure
  recovery are not supported. Unknown outcomes stop automatic retries.
- **Clear drawings and annotations** asks for confirmation, then removes AI objects,
  analysis annotations, manual drawings, and custom levels for the current symbol and interval.
  Indicators and alerts remain. Request an exact AI target when you want to delete only one object.
- An object may be outside the visible time/price range. Object state and application receipts
  do not prove screen pixels, professional pattern quality or vendor quote correctness.
- Minute availability depends on source/permissions; not all markets, minute sizes or operation combinations are accepted. Channels, boxes and ABC labels are not automatically recognized professional patterns. Chan analysis is not included. The 201 TA-Lib functions are primarily read-only; only the selected SMA/EMA/BBANDS outputs have a guarded drawing conversion.

Host integration uses `get_chart_context → prepare_chart_edit → apply_chart_edit → get_chart_edit_status`.
Read fresh context after approval and verify against independently retained approved parameters.
A `context_ref` is not a `chart_session`. Read-only `preview_chart_channel` and `verify_chart_drawings`
measure geometry/check parameters; neither selects patterns or grants drawing permission.
Legacy per-family tools manipulate explicit snapshots, not the guarded live-chart workflow.

Run `pnpm build:sidebar` and `pnpm test` for the build and complete Node/Python regression suite.
See the [v0.5.0 candidate acceptance notes](release-acceptance-v0.5.0.md) for scope, evidence, and remaining release gates. The full [function guide](chart-functions.md) separates read-only calculations from drawable results.
First-time automatic dependency preparation needs network access and may take several minutes.

### Host-provided Python runtime

Ordinary installs default to `DSH_KLINE_RUNTIME_MODE=auto`, preserving existing Python/venv selection and dependency preparation. Desktop applications, containers, and other hosts can set these variables before starting DSH:

| Environment variable | Meaning |
| --- | --- |
| `DSH_KLINE_PACKAGE_ROOT` | Optional absolute plugin package directory; otherwise resolved beside the plugin module, including nested installs. |
| `DSH_KLINE_PYTHON` | Path to the Python interpreter provided by the host. |
| `DSH_KLINE_RUNTIME_MODE` | `auto` (default) or `external`. |

`external` requires Python 3.11+ with the required dependencies already available. It only validates and launches the service: no venv creation, dependency installation, or interpreter fallback. The host must repair failures. This mode rejects `DSH_KLINE_VENV`, `--prepare-project`, and `--bootstrap-runtime`. `DSH_KLINE_DEFER_BOOTSTRAP` does not trigger background installation in this mode.

`DSH_KLINE_PYTHON` must identify the executable file (`python.exe` on Windows), not its directory. Automatic preparation distinguishes `PYTHON_NOT_FOUND`, `PYTHON_VERSION_TOO_OLD`, `PYTHON_EXECUTION_FAILED`, `PYTHON_VENV_UNAVAILABLE`, `PYTHON_DEPENDENCY_INSTALL_FAILED`, and `PYTHON_IMPORT_CHECK_FAILED`; an unusable Windows Store redirector is `PYTHON_STORE_ALIAS`. Candidate paths and outcomes are logged locally, without keys or a dump of the parent environment.

In `external` mode, the host owns the interpreter, dependency search paths, and isolation settings (such as `PYTHONPATH`, `PYTHONNOUSERSITE`, or Windows embedded Python's `._pth`); no other interpreter is discovered. `auto` mode uses the bounded discovery and repair described above. Set `DSH_KLINE_CHART_PORT=0` for a dynamic port. The MCP patch explicitly forwards runtime variables without changes to DSH core.

## Plugin update failures

For `ERR_PNPM_LOCKFILE_MISSING_DEPENDENCY`, `Broken lockfile`, or a subsequent pnpm policy error, see the [installation log diagnostic and lockfile recovery guide](installation-troubleshooting.en.md). Run `dsh-kline-doctor` in an independent npm execution environment without updating the broken profile first.

## Updates and license

See [Releases](https://github.com/FtShare-Lab/SuperKLine/releases) for version history. This project is released under the [MIT License](../LICENSE); frontend provenance is in [PROVENANCE.md](../PROVENANCE.md).

Maintainers changing tools, annotations, resources or the App bridge must regenerate the packaged catalog with `python scripts/generate-codex-catalog.py`; `--check` and regression tests detect stale catalogs.

The public `marketplace/ft-kline/` snapshot is generated from the same Codex package allowlist. After editing source, plugin manifests or README files, run `pnpm sync:codex-marketplace` and commit the generated files. CI runs `pnpm verify:codex-marketplace` and independently starts the directory in Desktop and CLI modes. Do not edit generated files directly; see [marketplace maintenance](https://github.com/FtShare-Lab/SuperKLine/blob/main/marketplace/README.md).

### DSH startup diagnostics

MCP discovery remains connected while Python is prepared; `dsh_kline_runtime_status` reports `preparing`, `recovering`, or `ready`. Backend restarts never replay operations with unknown outcomes. Chart registration retries without terminating other MCP tools.

Request `/dsh-kline/healthz` on the current DSH Web origin: 200 confirms the locator and HTTP backend instance agree; 503 identifies the failure. It does not check provider permissions or MCP tool execution. Historical `/dsh-kline/session?session=…` snapshots are not a health check. Use the locator's actual service port rather than assuming 8765.

Dependency logs remain in `bootstrap.log`; backend stderr is persisted to `logs/backend-<host_pid>.log` with one `.previous` rotation at approximately 1 MiB. The default cache is `~/.cache/dsh_kline` on macOS/Linux (honoring `XDG_CACHE_HOME`) or `%LOCALAPPDATA%\dsh_kline` on Windows. `DSH_KLINE_CACHE_DIR` overrides it; `DSH_KLINE_RUNTIME_DIR` independently overrides runtime files. Health responses never expose the service token.

## FtShare referral links

The website entry points to `https://ftai.chat/`; API key management and login returns point to `https://ftai.chat/api-keys`, following the FT financial-workbench UTM convention with `utm_source=dsh_kline` and `utm_medium=AI`. DSH uses `utm_campaign=dsh`; the Codex App uses `utm_campaign=codex`, and WorkBuddy uses `utm_campaign=workbuddy`. README links retain the `dsh` campaign as the DSH product entry.

Parameters travel only when a user opens the website link. They contain no API key, symbol, conversation, or user identifier, and add no background analytics requests. Access/signup attribution depends on FtShare's website analytics and report permissions. These links do not measure npm install sources or unique installations.

Reference: the [downstream bundle's key-registration link](https://github.com/FTShare-Lab/dsh-plugin-fft-bundle/blob/dev/packages/dsh-fft-bundle/README.md) and its [v1.0.4 changelog](https://github.com/FTShare-Lab/dsh-plugin-fft-bundle/blob/dev/CHANGELOG.md).

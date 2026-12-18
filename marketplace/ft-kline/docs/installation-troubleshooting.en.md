# Plugin installation and update troubleshooting

[中文](installation-troubleshooting.md)

## Read runtime status in the interface

In DSH charts, Settings → Runtime shows Python (including the detected version), dependencies and chart-service status. A status entry appears below the header when unavailable; resolve runtime issues before configuring an FtShare key. Dependency installation, verification and service startup are distinct, and completed installation does not prove the chart service is ready.

Missing or old Python and missing environment components link to the official installer. For dependency failures, check network access and the installation log. Check again only reads status: it does not install Python, modify configuration, save keys or replay drawings. Follow the restart/reload guidance after changing the environment; this button does not force reinstall anything.

Only the current host's live launcher can supply diagnostics. Missing, foreign or unreadable records stay unconfirmed rather than proving Python is absent. The interface shows safe versions, stages and fixed error codes, not environment variables, keys, interpreter paths or installer output. The Codex startup-status tool also returns these stages; the chart Runtime panel currently targets DSH.

FtShare errors provide separate actions: edit and test invalid keys, inspect endpoint access for permission failures, wait before checking rate limits, or test again after network recovery. Read-only tests never re-save credentials. Host-managed keys must be changed in host settings.

## Python runtime

Installing the package does not prove that its Python backend is ready. The plugin does not download or install the interpreter. It creates a virtual environment and installs dependencies after finding a working Python 3.11+. Python 3.12 or 3.13 does not require a separate 3.11 installation. On Windows, the launcher also tries Desktop's standard Python; trimmed distributions without `venv/ensurepip` cannot be used. macOS does not automatically select the app's private signed Python runtime.

The startup log reports `PYTHON_NOT_FOUND` for a missing interpreter, `PYTHON_VERSION_TOO_OLD` below 3.11, or `PYTHON_VENV_UNAVAILABLE` for missing environment modules. Quotes, indicators, and drawing cannot start in that state, while the UI may still describe preparation or recovery. An FtShare key cannot fix this prerequisite; changing keys or repeatedly uninstalling the plugin will not help.

On macOS, if `python3 --version` reports 3.9, install standard [Python 3.11+](https://www.python.org/downloads/) alongside it. Keep the existing Python and do not replace or delete system files; Homebrew is not required. The plugin checks `python3.13`, `python3.12`, `python3.11`, and common installation paths. Restart Desktop after installation and retry. Enable the Python Launcher on Windows; on Linux confirm that the selected installation provides `venv`/`ensurepip`. Advanced users may set `DSH_KLINE_PYTHON` to the full interpreter path before starting the host. An existing working environment can also be reused, so a missing system `python` command alone does not prove startup will fail.

## Identify the failing layer

If you can mention Super K-Line in ChatGPT Work but its tool list is empty, start a local conversation in **Codex → This computer**. If the tools are listed and a call returns `runtime_preparing`, wait for setup to finish and retry a read-only request. [Upstream issue](https://github.com/openai/codex/issues/68527)

The market invokes the host installer, which manages dependencies shared by several plugins in a profile. A K-Line update can therefore fail because another plugin has an incomplete lockfile entry. `ERR_PNPM_LOCKFILE_MISSING_DEPENDENCY` or `Broken lockfile: no entry for ...` identifies missing dependency records. A later `ERR_PNPM_RESOLUTION_POLICY_VIOLATIONS_UNHANDLED` must not mask that failure; the policy error alone does not prove that waiting 24 hours will help.

A K-Line release cannot directly repair the host profile. Avoid repeated uninstalls, deleting the profile, or globally disabling supply-chain checks.

## Analyze one failed installation log offline

With Node.js 22.19+, select the exported log for the failed operation, or `.plugin-manager/logs/<operation>/pnpm.log` inside its actual profile. This command downloads the diagnostic in an independent npm execution environment rather than adding it to the broken profile:

```sh
npx --yes --package @ftshare-lab/dsh-kline@0.6.19 dsh-kline-doctor --log "/path/to/pnpm.log" --language en
```

Alternatively, run `node scripts/dsh-kline-doctor.mjs --log "/path/to/pnpm.log" --language en` inside an extracted package. Add `--json` for structured output. The tool reads only that file. It does not upload logs, echo raw lines, credentials or paths, invoke installers, or modify profiles or policies. The input limit is 2 MiB; export a single operation log for larger files.

Exit codes: `1` identifies a supported installation error, `0` means unclassified, and `2` means invalid input. An unclassified result does not certify installation success. A historical log cannot verify the current profile state.

## Recover missing lockfile records

1. Identify the affected profile directory and the host's pnpm version. Do not run profile repair in the K-Line source checkout or assume that global pnpm matches the bundled version.
2. Stop concurrent installer writes. Back up `package.json`, `pnpm-lock.yaml` and `pnpm-workspace.yaml` if present. Keep other plugin declarations, settings and data.
3. In that profile, use the host-matched pnpm to attempt the following repair. Scripts are ignored for this recovery step; retry the regular host update and startup afterward.

```sh
pnpm install --no-frozen-lockfile --lockfile-only --fix-lockfile --ignore-scripts
```

4. Review the diff: missing package/snapshot records should be restored and plugin versions should still match their declarations. Investigate unrelated upgrades or policy changes. Some pnpm versions automatically add `minimumReleaseAgeExclude` entries; do not blindly accept them or disable global policy to force success.
5. Verify the dependency graph and retry the update in the market. A successful exit with missing records is not a successful repair.

```sh
pnpm install --frozen-lockfile --ignore-scripts
```

If this still fails on the actual host version, test a targeted rebuild on a backup: remove only the confirmed broken dependency entry from the lockfile's importer, retain its version declaration in `package.json`, then regenerate and review the lockfile. This is a manual recovery option, not an automatic tool action or an instruction to remove the plugin or arbitrary lines.

## Tested scope

On 2026-12-07, isolated tests used DSH Desktop 0.2.2-rc.3's Node 24.21.0/pnpm 11.28.5 and official npm pnpm 12.26.0. Both the fix-lockfile approach and targeted importer rebuild restored a missing `billion-context@0.1.219(@types/node@16.9.1)` entry, passed a subsequent frozen install, and allowed K-Line 0.6.14 → 0.6.16 to update while retaining the billion-context and Node types versions.

On 11.28.5, `--lockfile-only` alone could exit successfully while leaving the broken entry. Do not equate its exit code with repair, or claim that fix-lockfile fails on every 12.x release. The trailing policy error in the original feedback was not fully reproduced. Existing user profiles were unchanged; the original desktop market update-button flow was not verified.

References: [pnpm install options](https://pnpm.io/cli/install), [the market maintainer's related lockfile/policy report](https://github.com/dsh-market/dsh-market/issues/1075).

## Why Python 3.11+ is currently required

Relaxing the launcher check alone does not establish compatibility. An isolated check on 2026-12-09 found:

| Python | Current result |
| --- | --- |
| 3.9 | Pinned MCP 1.30.0 and pydantic-settings 2.14.2 require Python 3.10+; the current dependency stack cannot be installed directly. |
| 3.10 | Dependency declarations permit it, but TA-Lib 0.8.2 publishes no cp310 wheel. A fresh local macOS 3.10 install fell back to a source build and failed on missing `ta-lib/ta_defs.h`. This is not an ordinary-user install pass. |
| 3.11, 3.12, 3.13 | Covered by existing cross-platform installation and behavior checks; OS, network and account restrictions still apply. |

Sources: [MCP 1.30.0](https://pypi.org/project/mcp/1.30.0/), [pydantic-settings 2.14.2](https://pypi.org/project/pydantic-settings/2.14.2/), and [TA-Lib 0.8.2 release files](https://pypi.org/project/TA-Lib/0.8.2/#files). A declared Python range does not guarantee binary wheels for every interpreter. The 3.10 failure does not prove that manual native-library setup is impossible; it fails the plugin's existing no-native-build installation expectation.

Keeping system Python 3.9 while running the plugin with an independent 3.11+ interpreter is different from running the plugin directly on 3.9. Automatic interpreter download is not implemented and is not yet a supported installation path.

#!/usr/bin/env python3
"""Copy a Codex ZIP or marketplace directory into a clean Unicode/space path."""
from __future__ import annotations

import os
import json
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path


def probe_launcher(destination: Path, env: dict[str, str], *, desktop: bool, workbuddy: bool = False) -> None:
    """Exercise the installed Node front door, not a direct Python import."""
    node = shutil.which("node")
    if not node: raise RuntimeError("Node is required for the installed Codex launcher")
    prepared_env = {key: value for key, value in env.items() if not key.startswith(("DSH_", "FT_KLINE_", "FTSHARE_"))}
    prepared_env.update({"DSH_KLINE_RUNTIME_MODE": "external", "DSH_KLINE_PYTHON": sys.executable})
    command = [node, str(destination / "scripts/run-ft-kline.mjs")]
    if workbuddy:
        home = str(destination.parent / "WorkBuddy home")
        prepared_env.update(HOME=home, USERPROFILE=home)
        launcher = str(destination / "scripts/run-workbuddy.mjs")
        config = json.loads(subprocess.check_output([node, launcher, "--config"], env=prepared_env))
        entry = config["mcpServers"]["superkline"]
        assert entry["type"] == "stdio" and len(entry["args"]) == 1 and Path(entry["args"][0]).samefile(launcher) and "env" not in entry
        command = [entry["command"], *entry["args"]]
        if (destination / ".codebuddy-plugin/plugin.json").is_file():
            manifest = json.loads((destination / ".codebuddy-plugin/plugin.json").read_text(encoding="utf-8"))
            assert manifest["name"] == "superkline" and manifest["mcpServers"] == "./.mcp.json"
            assert manifest["skills"] == "./skills" and (destination / "skills/superkline/SKILL.md").is_file()
            servers = json.loads((destination / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
            assert servers == {"ft-kline": {"type": "stdio", "command": "node",
                                              "args": ["${CODEBUDDY_PLUGIN_ROOT}/scripts/run-workbuddy.mjs"]}}
            command = [node, servers["ft-kline"]["args"][0].replace("${CODEBUDDY_PLUGIN_ROOT}", str(destination))]
    full_workbuddy = workbuddy and "--workbuddy-runtime" in sys.argv[2:]
    if full_workbuddy and not desktop:
        subprocess.run([*command, "--bootstrap-runtime"], cwd=destination, env=prepared_env,
                       check=True, timeout=360, stdout=subprocess.DEVNULL)
    process = subprocess.Popen(command, cwd=destination,
                               env=prepared_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    responses: queue.Queue = queue.Queue()
    def read():
        for line in process.stdout:
            try: responses.put(json.loads(line))
            except ValueError: continue
    threading.Thread(target=read, daemon=True).start()
    sequence = 0
    def request(method, params=None, timeout=10):
        nonlocal sequence
        sequence += 1
        process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": sequence, "method": method, "params": params or {}}) + "\n")
        process.stdin.flush()
        deadline = time.monotonic() + timeout
        while True:
            response = responses.get(timeout=max(0.01, deadline - time.monotonic()))
            if response.get("id") != sequence: continue
            if "error" in response: raise RuntimeError(str(response["error"]))
            return response["result"]
    try:
        capability = {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]}}} if desktop else {}
        request("initialize", {"protocolVersion": "2025-11-25", "capabilities": capability,
                               "clientInfo": {"name": "packed-smoke", "version": "1"}}, timeout=5)
        process.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        process.stdin.flush()
        # Cache exactly the first catalog, as desktop hosts may do. Never
        # refresh it in response to readiness or list_changed notifications.
        tools = request("tools/list")["tools"]
        names = {tool["name"] for tool in tools}
        assert "analyze_kline" in names, "the first catalog must contain the real tools"
        analyze = next(tool for tool in tools if tool["name"] == "analyze_kline")
        assert bool(analyze.get("_meta", {}).get("ui", {}).get("resourceUri")) is desktop
        if workbuddy:
            for tool in tools:
                if tool["name"] in {"analyze_kline", "analyze_kline_rows", "reopen_chart"}:
                    assert tool.get("_meta", {}).get("workbuddy", {}).get("ui", {}).get("launchSurface") == ("inline" if desktop else None)
        resources = request("resources/list")["resources"]
        assert bool(resources) is desktop
        if desktop:
            html = request("resources/read", {"uri": "ui://ft-kline/chart-v8"})["contents"][0]["text"]
            assert ("const workBuddy = true;" in html) is workbuddy
            apply = next(tool for tool in tools if tool["name"] == "apply_chart_edit")
            assert bool(apply.get("_meta", {}).get("ui", {}).get("resourceUri")) is workbuddy
            app = next(tool for tool in tools if tool["name"] == "ft_kline_app_action")
            assert app["_meta"]["ui"]["visibility"] == ["app"]
        if workbuddy and not full_workbuddy:  # Discovery is independent of first-run Python downloads.
            assert ("prepare_chart_edit" in names) is desktop
            return
        deadline = time.monotonic() + 30
        while True:
            status = request("tools/call", {"name": "ft_kline_runtime_status", "arguments": {}})
            if status.get("isError") or time.monotonic() > deadline: raise RuntimeError("Installed launcher did not become ready")
            if status["structuredContent"]["phase"] == "ready": break
            time.sleep(0.1)
        assert ("prepare_chart_edit" in names) is desktop
        health = request("tools/call", {"name": "health", "arguments": {}})["structuredContent"]
        assert health["interactive_chart"] is desktop
        ready = request("tools/call", {"name": "ft_kline_runtime_status", "arguments": {}})["structuredContent"]
        assert ready["request_ready"] and ready["phase"] == ready["runtime"]["stage"] == "ready"
        assert health["client"] == ("desktop" if desktop else "cli")
        rows = [{"time": 1700000000 + i * 86400, "open": 100 + i, "high": 102 + i,
                 "low": 99 + i, "close": 101 + i, "volume": 1000 + i} for i in range(40)]
        sample = [dict(row, time=f"2026-12-{14+i}") for i, row in enumerate(rows[:3])]
        compact = request("tools/call", {"name": "analyze_kline_rows", "arguments": {
            "symbol": "TEST.X", "rows": sample, "data_source": "synthetic", "compact": True}})
        summary = compact["structuredContent"]
        assert summary["count"] == 3 and summary["last_close"] == 103 and summary["chart_ready"] is desktop
        assert summary["freshness"] == "provided_by_caller" and summary["source"] == "synthetic"
        assert not {"chart", "metrics", "indicator_last", "warnings"} & summary.keys()
        assert "chartCommands" not in compact["content"][0]["text"]
        if desktop:
            assert summary["chart_display"]["receipt"] == "pending"
            assert summary["chart_display"]["rendered"] is None and summary["chart_display"]["visible"] is None
            assert summary["chart_payload"]["context_ref"] == summary["context_ref"]
            assert summary["chart_payload"]["indicators"] == []
            assert summary["chart_payload"]["start_time"] == 1797177600
        chart = request("tools/call", {"name": "analyze_kline_rows", "arguments": {"symbol": "TEST.X", "rows": rows, "limit": 30, "data_source": "ftshare-mcp"}})
        assert chart["structuredContent"]["source"] == "ftshare-mcp" and chart["structuredContent"]["count"] == 30
        assert not chart.get("isError") and chart["structuredContent"]["chart_ready"] is desktop
        if desktop:
            context_ref = chart["structuredContent"]["context_ref"]
            state = request("tools/call", {"name": "ft_kline_app_action", "arguments": {
                "action": "ftai_oauth", "app_instance": "packed-signin-view",
                "arguments": {"operation": "status", "context_ref": context_ref}}})["structuredContent"]
            assert set(state) == {"ok", "phase", "persistent", "connected"}, list(state)
            observation = request("tools/call", {"name": "get_chart_context", "arguments": {"context_ref": context_ref, "detail": "full"}})
            assert not (observation.get("_meta") or {}).get("ui"), "a read must not spawn an empty chart"
            context = observation["structuredContent"]
            assert context["chart_display"]["receipt"] == "pending"
            catalog = request("tools/call", {"name": "list_chart_functions", "arguments": {}})["structuredContent"]
            assert {"pivot_candidates", "conditional_annotation", "regression_channel"} <= {f["name"] for f in catalog["functions"]}
            binding = {"context_ref": context_ref, "expected_revision": context["revision"],
                       "chart_session": context["source_chart_session"], "symbol": "TEST.X"}
            points = [{"label": label, "time": str(rows[index]["time"]), "price": float(price)}
                      for label, index, price in zip("0ABC", (15, 20, 25, 30), (120, 110, 115, 105))]
            calculated = request("tools/call", {"name": "run_chart_function", "arguments": {
                **binding, "function": "labeled_polyline", "parameters": {"points": points}}})["structuredContent"]
            evidence = calculated["summary"]["interpretation"]
            assert evidence["selection_source"] == "caller_supplied_points"
            assert evidence["elliott_wave_validated"] is False
            assert evidence["measurements"]["c_length_relative_to_a"] == 1
            prepared = request("tools/call", {"name": "prepare_chart_edit", "arguments": {
                **binding, "request_id": "packed-abc-evidence", "edit": {"kind": "labeled_polyline", "action": "create",
                "result_ref": calculated["result_ref"]}}})["structuredContent"]
            assert prepared["apply_status"] == "not_requested"
            assert prepared["object"]["interpretation"]["wave_completion"] == "not_determined"
            # The ABC candidate reserves its revision. Use an independent chart.
            fresh = request("tools/call", {"name": "analyze_kline_rows", "arguments": {
                "symbol": "TEST.X", "rows": rows, "limit": 30}})["structuredContent"]
            context_ref = fresh["context_ref"]
            assert context_ref != binding["context_ref"]
            binding = {"context_ref": context_ref, "expected_revision": fresh["revision"],
                       "chart_session": fresh["chart_session"], "symbol": "TEST.X"}
            edits = []
            for name in ("SMA", "EMA", "BBANDS"):
                ta = request("tools/call", {"name": "run_ta_function", "arguments": {
                    **binding, "function": name, "parameters": {"timeperiod": 10}}})["structuredContent"]
                edits.append({"kind": ta["selectable_render_targets"][0]["kind"], "action": "create",
                              "ta_result_ref": ta["result_ref"]})
            batch = request("tools/call", {"name": "prepare_chart_edit", "arguments": {
                **binding, "request_id": "packed-ta", "edit": {"kind": "drawing_batch", "action": "create",
                "edits": edits}}})["structuredContent"]
            assert batch.get("ok"), (batch.get("error"), batch.get("message"))
            operation = {"context_ref": context_ref, "candidate_chart_session": batch["candidate_chart_session"]}
            committed = request("tools/call", {"name": "apply_chart_edit", "arguments": operation})
            assert committed["structuredContent"]["state_commit"]
            assert bool(committed.get("_meta")) is workbuddy
            readback = request("tools/call", {"name": "get_chart_edit_status", "arguments": operation})
            status = readback["structuredContent"]
            assert not readback.get("_meta") and "chart_payload" not in status
            assert status["ui_receipt"] == "not_reported" and status["history_state"] == "awaiting_confirmation"
            assert not status["history_session"]
            reopened = request("tools/call", {"name": "reopen_chart", "arguments": {"context_ref": context_ref}})["structuredContent"]
            assert reopened["chart_payload"]["context_ref"] == context_ref and reopened["current_edit"]
            assert reopened["ui_receipt"] == "not_reported" and not reopened["history_session"]
            print("PASS packed TA batch without UI receipt:", "WorkBuddy" if workbuddy else "Codex")
    finally:
        process.stdin.close()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        process.stdout.close()


def main() -> int:
    os.environ["SUPERKLINE_METRICS"] = "off"
    version = json.loads((Path(__file__).resolve().parent.parent / "package.json").read_text(encoding="utf-8"))["version"]
    archive = Path(sys.argv[1] if len(sys.argv) > 1 else f"release/ft-kline-v{version}.zip").resolve()
    if not archive.exists(): raise SystemExit(f"package not found: {archive}")
    temporary = Path(tempfile.mkdtemp(prefix="ft-kline-codex-smoke-"))
    try:
        destination = temporary / "全新 安装 Super K-Line"
        if archive.is_dir():
            shutil.copytree(archive, destination, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
        else:
            with zipfile.ZipFile(archive) as package:
                package.extractall(destination)
        wb_plugin = "--workbuddy-plugin" in sys.argv[2:]
        if "--workbuddy-marketplace" in sys.argv[2:]:
            catalog = json.loads((destination / ".codebuddy-plugin/marketplace.json").read_text(encoding="utf-8"))
            assert catalog["name"] == "ftshare"
            [entry] = [plugin for plugin in catalog["plugins"] if plugin["name"] == "superkline"]
            assert entry["source"] == "./marketplace/workbuddy" and entry["version"] == version
            destination = destination / entry["source"]
            manifest = json.loads((destination / ".codebuddy-plugin/plugin.json").read_text(encoding="utf-8"))
            assert manifest["name"] == entry["name"] and manifest["version"] == version
            wb_plugin = True
        manifests = (".codebuddy-plugin/plugin.json",) if wb_plugin else ("plugin.json", ".codex-plugin/plugin.json", "mcp.json")
        for required in (*manifests, ".mcp.json", "codex_server.py", "codex_runtime/state.py"):
            if not (destination / required).is_file(): raise SystemExit(f"missing packaged file: {required}")
            if not os.access(destination / required, os.R_OK): raise SystemExit(f"packaged file is not readable: {required}")
        for forbidden in ("chart_service.py", "server.py", "cordis.patch.yml"):
            if (destination / forbidden).exists(): raise SystemExit(f"DSH-only file leaked into Codex package: {forbidden}")
        if wb_plugin:
            assert "--workbuddy-runtime" in sys.argv[2:]
            assert not (destination / ".codex-plugin").exists()
            for desktop in (False, True):
                probe_launcher(destination, dict(os.environ), desktop=desktop, workbuddy=True)
            print("WorkBuddy marketplace plugin smoke passed")
            return 0
        text = (destination / "mcp.json").read_text(encoding="utf-8")
        if "${PLUGIN_ROOT}/scripts/run-ft-kline.mjs" not in text: raise SystemExit("mcp.json does not use PLUGIN_ROOT")
        env = {key: value for key, value in os.environ.items() if key not in {"FTSHARE_API_KEY", "FTSHARE_API_KEY_FILE", "DSH_KLINE_SETTINGS_KEY_FILE", "DSH_KLINE_HOST_PID", "DSH_KLINE_RUNTIME_DIR", "DSH_KLINE_CACHE_DIR"}}
        env.update({"FT_KLINE_CLIENT": "cli", "FT_KLINE_CODEX_MEMORY_ONLY": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        probe = "import codex_server; assert codex_server.IS_CLI; assert not any(name.startswith('get_chart_context') for name in codex_server.mcp._tool_manager._tools)"
        completed = subprocess.run([sys.executable, "-c", probe], cwd=destination, env=env, text=True, capture_output=True, timeout=20)
        if completed.returncode: raise SystemExit(completed.stderr or completed.stdout)
        probe_launcher(destination, env, desktop=False)
        probe_launcher(destination, env, desktop=True)
        for desktop in (False, True):
            probe_launcher(destination, env, desktop=desktop, workbuddy=True)
        # Windows GitHub runners can retain a cp1252 console.  The destination
        # deliberately contains Chinese characters to test installation paths,
        # so render it as ASCII escapes instead of failing after a successful
        # smoke test merely while writing the diagnostic.
        displayed_destination = str(destination).encode("ascii", "backslashreplace").decode("ascii")
        print(f"Codex package smoke passed: {displayed_destination}")
        return 0
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())

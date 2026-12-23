"""Opt-in local preview. No network, identifiers, query payloads or raw errors."""
from __future__ import annotations

import json
import os
import time
from functools import wraps
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOSTS = ("dsh", "codex", "workbuddy", "ftai-desktop")
UI_EVENTS = frozenset("""
chart_attempt chart_visible chart_failed
open_host open_ui open_auto visible_host visible_ui visible_auto
draw_ui draw_ftai compare_ui watch_add watch_remove minute_select
pattern_query pattern_found pattern_empty pattern_denied pattern_auth pattern_error
pattern_image pattern_image_error
ref_welcome ref_settings_account ref_settings_docs ref_settings_website ref_market
ref_source ref_about ref_recovery ref_pattern
""".split())
MCP_TOOLS = ("search", "fetch", "analyze", "rows", "scan", "draw", "indicator")
MCP_EVENTS = {"mcp_" + name for name in MCP_TOOLS} | {"mcp_failed", "mcp_slow", "mcp_reuse"}
ACTIVE = ("chart", "draw", "scan", "compare", "chart_visible", "draw_ui", "draw_ftai", "compare_ui")
# This is observed endpoint access, never a subscription or account claim.
ACCESS = ("daily", "history", "news", "realtime")
EVENTS = frozenset((*ACTIVE, *ACCESS, *UI_EVENTS, *MCP_EVENTS, "first_attempt", "first_visible",
                    "oauth_welcome", "oauth_settings", "oauth_header", "oauth_cancel", "oauth_browser",
                    "ftai_host_auth", "public", "other", "oauth_start", "oauth_ok",
                    "oauth_fail", "key_ok", "chart_error", "history_denied",
                    "news_denied", "realtime_denied"))


def host():
    if os.getenv("FT_KLINE_HOST") in ("workbuddy", "ftai-desktop"):
        return os.environ["FT_KLINE_HOST"]
    return "codex" if os.getenv("FT_KLINE_CODEX_MEMORY_ONLY") == "1" else "dsh"


def _today():
    return datetime.now(timezone(timedelta(hours=8))).date()


def _root():
    return Path.home() / ".config" / "superkline-metrics"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def enabled():
    return os.getenv("SUPERKLINE_METRICS") == "local"


def track_tool(category):
    """Count selected MCP executions, never their arguments, symbols or errors."""
    if category not in MCP_TOOLS:
        raise ValueError("unknown metrics category")

    def decorate(fn):
        @wraps(fn)
        async def measured(*args, **kwargs):
            if not enabled():
                return await fn(*args, **kwargs)
            started = time.monotonic()
            events = ["mcp_" + category]
            try:
                result = await fn(*args, **kwargs)
                if getattr(result, "isError", False):
                    events.append("mcp_failed")
                elif category == "rows" and kwargs.get("data_source") == "ftshare-mcp":
                    events.append("mcp_reuse")
                return result
            except Exception:
                events.append("mcp_failed")
                raise
            finally:
                if time.monotonic() - started > 3:
                    events.append("mcp_slow")
                _record(events)
        return measured
    return decorate


def record_ui(events):
    if not isinstance(events, list) or len(events) > 32 or not all(
            isinstance(e, str) and e in UI_EVENTS for e in events):
        return {"ok": False, "error": "invalid_events"}
    if events:
        _record(events)
    return {"ok": True}


def record(event: str) -> None:
    if event in EVENTS:
        _record([event])


def _record(events):
    if not enabled():
        return
    try:
        from filelock import FileLock
        from tempfile import NamedTemporaryFile

        root = _root()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        if root.is_symlink() or (os.name == "posix" and
                (root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077)):
            return
        path = root / (host() + ".json")
        with FileLock(str(path) + ".lock", timeout=0.1, poll_interval=0.01):
            today = _today()
            first = (today - timedelta(days=29)).isoformat()
            data = {k: v for k, v in _read(path).items() if first <= k <= today.isoformat()}
            counts = data.setdefault(today.isoformat(), {})
            for event in events:
                # First observation in retained history, across concurrent panels.
                if event in ("chart_attempt", "chart_visible") and not any(
                        row.get(event) for row in data.values()):
                    counts["first_" + event.removeprefix("chart_")] = 1
                counts[event] = counts.get(event, 0) + 1
            with NamedTemporaryFile("w", dir=root, delete=False) as tmp:
                json.dump(data, tmp)
            try:
                os.replace(tmp.name, path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
    except Exception:
        # Storage failures must never change a chart, login or data result.
        return


def snapshot():
    """One local profile per host. No cross-device/person deduplication."""
    rows = []
    today = _today()
    for host in HOSTS:
        root = _root()
        if host == "ftai-desktop" and os.getenv("FT_KLINE_HOST") != host:
            # FtAi launches its Python worker with an isolated HOME.
            root = root.parent / "superkline-ftai/profile/.config/superkline-metrics"
        try:
            data = _read(root / (host + ".json"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        for offset in range(30):
            day = (today - timedelta(days=offset)).isoformat()
            if not isinstance(data.get(day), dict):
                continue
            counts = {k: v for k, v in data[day].items() if k in EVENTS and type(v) is int and v > 0}
            active = int(any(k in counts for k in ACTIVE))
            level = next((k for k in reversed(ACCESS) if k in counts),
                         "other" if "other" in counts else "unknown")
            rows.append(dict(day=day, host=host, active=active, counts=counts, level=level))
    return {"schema": 1, "through": today.isoformat(), "rows": rows}


if __name__ == "__main__":
    print(json.dumps(snapshot()))

"""Host-scoped daily counts. Only fixed event keys and integer totals are retained."""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from contextvars import ContextVar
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
pattern_open pattern_page pattern_refresh pattern_date pattern_view pattern_settings
minute_15 custom_range drawing_open indicator_edit
""".split())
MCP_TOOLS = ("search", "fetch", "analyze", "rows", "scan", "draw", "indicator")
MCP_EVENTS = {"mcp_" + name for name in MCP_TOOLS} | {"mcp_failed", "mcp_slow", "mcp_reuse"}
ACTIVE = ("chart", "draw", "scan", "compare", "chart_visible", "draw_ui", "draw_ftai", "compare_ui")
# This is observed endpoint access, never a subscription or account claim.
ACCESS = ("daily", "history", "news", "realtime")
SDK_EVENTS = frozenset("""
sdk_data sdk_empty sdk_unknown sdk_auth sdk_restricted sdk_limited sdk_network sdk_failed sdk_slow
access_free access_basic access_advanced access_pro cache_fresh cache_fallback
""".split())
EVENTS = frozenset((*SDK_EVENTS, *ACTIVE, *ACCESS, *UI_EVENTS, *MCP_EVENTS, "first_attempt", "first_visible",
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


def private_root():
    root = _root()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.is_symlink() or (os.name == "posix" and
            (root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077)):
        raise PermissionError()
    return root


def sharing_available():
    if os.getenv("SUPERKLINE_METRICS", "share") != "share" or os.getenv("CI"):
        return False
    from core.usage_upload import ENDPOINT
    return ENDPOINT.startswith("https://")


def mode():
    try:
        policy = os.getenv("SUPERKLINE_METRICS", "share")
        if policy not in ("local", "share") or (os.getenv("CI") and policy != "local"):
            return "off"
        path = _root() / (host() + ".mode")
        choice = _read(path) if path.exists() else policy
        if choice == "share":
            return "share" if sharing_available() else "local"
        return "local" if choice == "local" else "off"
    except Exception:
        return "off"


def enabled():
    return mode() != "off"


def settings():
    choice = mode()
    policy = os.getenv("SUPERKLINE_METRICS", "share")
    return {"local_metrics": choice != "off", "metrics_mode": choice,
            "metrics_can_share": sharing_available(),
            "metrics_locked": policy not in ("share", "local") or bool(os.getenv("CI"))}



# Explicit versioned paths checked against FtShare's four-tier table on 2026-12-23.
# A nonempty response is evidence of endpoint access only. Never infer billing.
_TIERS = {
    "v1/stock-candlesticks": "free", "v1/index-candlesticks": "free",
    "v1/etf-candlesticks": "free", "v1/global-index/daily-kline": "free",
    "v1/eastmoney-us-stock-daily-ohlc": "free", "v1/company-list": "free",
    "v1/eastmoney-sector-flow": "free", "v1/abnormal-trading-details": "free",
    "v2/stock_minutes": "basic", "v2/index_minutes": "basic", "v2/etf_minutes": "basic",
    "v2/hk/hk-candlesticks": "basic", "v2/limit-event-timeline-3s": "basic",
    "v3/supply-chain/subsubindustry-companies": "basic",
    "v3/kline-pattern-annotations": "advanced", "v3/semantic-search-news": "advanced",
    "v4/stock-realtime-minute-kline": "pro",
}
_TIER_EVENT = {"api/" + key.replace("/", "/market/data/", 1): "access_" + value
               for key, value in _TIERS.items()}
_PROBE = ContextVar("ftshare_connection_probe", default=False)


@contextmanager
def connection_probe():
    marker = _PROBE.set(True)
    try:
        yield
    finally:
        _PROBE.reset(marker)


def _sdk_result(result, raw):
    if raw:
        if not isinstance(result, dict) or str(result.get("code")) not in ("0", "200"):
            return "sdk_unknown"
        result = result.get("data")
    if isinstance(result, dict):
        result = result.get("records", result.get("items"))
    if isinstance(result, list):
        if not result:
            return "sdk_empty"
        return "sdk_data" if isinstance(result[0], dict) and result[0] else "sdk_unknown"
    if isinstance(getattr(result, "empty", None), bool):
        return "sdk_empty" if result.empty else "sdk_data"
    return "sdk_unknown"


def observe_sdk(get, classify):
    """Observe this client's existing calls. Never log request parameters or response data."""
    @wraps(get)
    def measured(path, *args, **kwargs):
        if _PROBE.get() or not enabled():
            return get(path, *args, **kwargs)
        start = time.monotonic()
        events = []
        try:
            result = get(path, *args, **kwargs)
        except Exception as exc:
            try:
                code, _ = classify(exc)
                events.append({
                    "invalid_key": "sdk_auth", "auth_required": "sdk_auth",
                    "capability_limited": "sdk_restricted", "rate_limited": "sdk_limited",
                    "upstream_unavailable": "sdk_network",
                }.get(code, "sdk_failed"))
            except Exception:
                events.append("sdk_failed")
            raise
        else:
            try:
                state = _sdk_result(result, kwargs.get("raw"))
                events.append(state)
                if state == "sdk_data" and path in _TIER_EVENT:
                    events.append(_TIER_EVENT[path])
            except Exception:
                events = ["sdk_unknown"]
            return result
        finally:
            if time.monotonic() - start > 3:
                events.append("sdk_slow")
            _record(events)
    measured._superkline_observed = True
    return measured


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


def handle_ui(args):
    if "mode" in args:
        from core.usage_upload import configure
        if set(args) != {"mode"} or settings()["metrics_locked"]:
            return {"ok": False, "error": "invalid_mode"}
        return configure(args["mode"])
    return record_ui(args.get("events"))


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
        from core import usage_upload

        root = private_root()
        path = root / (host() + ".json")
        with FileLock(str(path) + ".lock", timeout=0.1, poll_interval=0.01):
            choice = mode()
            if choice == "off":
                return
            today = _today()
            first = (today - timedelta(days=29)).isoformat()
            data = {k: v for k, v in _read(path).items() if first <= k <= today.isoformat()}
            counts = data.setdefault(today.isoformat(), {})
            batch = list(events)
            for event in events:
                # First observation in retained history, across concurrent panels.
                if event in ("chart_attempt", "chart_visible") and not any(
                        row.get(event) for row in data.values()):
                    first_event = "first_" + event.removeprefix("chart_")
                    counts[first_event] = 1
                    batch.append(first_event)
                counts[event] = counts.get(event, 0) + 1
            usage_upload.atomic(path, data)
            if choice == "share":
                usage_upload.enqueue(root, host(), batch, today)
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

"""Opt-in local preview. No network, identifiers, query payloads or raw errors."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOSTS = ("dsh", "codex", "workbuddy")
ACTIVE = ("chart", "draw", "scan", "compare")
# This is observed endpoint access, never a subscription or account claim.
ACCESS = ("daily", "history", "news", "realtime")
EVENTS = frozenset((*ACTIVE, *ACCESS, "public", "other", "oauth_start", "oauth_ok",
                    "oauth_fail", "key_ok", "chart_error", "history_denied",
                    "news_denied", "realtime_denied"))


def host():
    if os.getenv("FT_KLINE_HOST") == "workbuddy":
        return "workbuddy"
    return "codex" if os.getenv("FT_KLINE_CODEX_MEMORY_ONLY") == "1" else "dsh"


def _today():
    return datetime.now(timezone(timedelta(hours=8))).date()


def _root():
    return Path.home() / ".config" / "superkline-metrics"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def record(event: str) -> None:
    if os.getenv("SUPERKLINE_METRICS") != "local" or event not in EVENTS:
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
        data = _read(_root() / (host + ".json"))
        for offset in range(30):
            day = (today - timedelta(days=offset)).isoformat()
            if day not in data:
                continue
            counts = {k: v for k, v in data[day].items() if k in EVENTS and type(v) is int and v > 0}
            active = int(any(k in counts for k in ACTIVE))
            level = next((k for k in reversed(ACCESS) if k in counts),
                         "other" if "other" in counts else "unknown")
            rows.append(dict(day=day, host=host, active=active, counts=counts, level=level))
    return {"schema": 1, "through": today.isoformat(), "rows": rows}


if __name__ == "__main__":
    print(json.dumps(snapshot()))

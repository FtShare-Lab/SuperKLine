"""Daily aggregate transport. No account fields, hardware ID or raw actions."""
from __future__ import annotations

import json
import os
import secrets
import sys
import threading
import time
from datetime import timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

from filelock import FileLock

from core import usage_metrics as usage

# A single fixed HTTPS origin. Never inherit market credentials, cookies or redirects.
ENDPOINT = "https://sk-usage-ingest.jpryeoh.workers.dev/v1/counts"
_guard = threading.Lock()
_pending = set()


def atomic(path, data):
    with NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        json.dump(data, tmp, separators=(",", ":"))
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def configure(choice):
    if choice not in ("off", "local", "share") or (choice == "share" and not usage.sharing_available()):
        return {"ok": False, "error": "invalid_mode"}
    try:
        root = usage.private_root()
        host = usage.host()
        with FileLock(str(root / (host + ".json.lock")), timeout=1):
            atomic(root / (host + ".mode"), choice)
            if choice != "share":
                # Forget pending writes. No retroactive uploads when sharing resumes.
                (root / (host + ".outbox")).unlink(missing_ok=True)
        return {"ok": True, **usage.settings()}
    except Exception:
        return {"ok": False, "error": "storage_unavailable"}


def enqueue(root, host, events, today):
    """Called with the host file lock held. Only count events during shared mode."""
    path = root / (host + ".outbox")
    data = usage._read(path)
    if data.get("day") != today.isoformat():
        active_days = [d for d in data.get("active_days", [])
                       if (today - timedelta(days=7)).isoformat() <= d < today.isoformat()]
        data = dict(day=today.isoformat(), key=secrets.token_hex(32), counts={},
                    revision=0, active_days=active_days)
    for event in events:
        if event in usage.EVENTS:
            data["counts"][event] = min(100000, data["counts"].get(event, 0) + 1)
            if event in usage.ACTIVE and data["day"] not in data["active_days"]:
                data["active_days"].append(data["day"])
    data["revision"] += 1
    atomic(path, data)
    schedule(root, host, max(4, min(60, data.get("after", 0) - time.time())))


def schedule(root, host, delay):
    with _guard:
        if (root, host) in _pending:
            return
        _pending.add((root, host))
        timer = threading.Timer(delay, flush, args=(root, host))
        timer.daemon = True
        timer.start()


def post(key, body):
    import requests
    with requests.Session() as session:
        session.trust_env = False
        # Respect system routing without importing .netrc credentials.
        proxies = requests.utils.get_environ_proxies(ENDPOINT)
        # On macOS a lone NO_PROXY hides System Settings proxies in urllib.
        # Requests returns an empty mapping for an explicit bypass.
        if sys.platform == "darwin" and set(proxies) == {"no"}:
            from _scproxy import _get_proxies
            proxies = _get_proxies() or {}
        session.proxies.update(proxies)
        response = session.post(ENDPOINT, json=body, headers={"X-Report-Key": key},
                                timeout=(3, 5), allow_redirects=False)
        return response.status_code == 200 and response.json() == {"ok": True}


def flush(root, host):
    with _guard:
        _pending.discard((root, host))
    try:
        if not ENDPOINT or host != usage.host() or root != usage._root() or usage.mode() != "share":
            return
        path = root / (host + ".outbox")
        lock = FileLock(str(root / (host + ".json.lock")), timeout=1)
        with lock:
            data = usage._read(path)
            today = usage._today()
            if data.get("day") != today.isoformat() or data["revision"] <= data.get("sent", 0):
                return
            wait = data.get("after", 0) - time.time()
            if 0 < wait <= 60:
                return schedule(root, host, wait + 0.1)
            counts = {k: n for k, n in data["counts"].items()
                      if k in usage.EVENTS and type(n) is int and 0 < n <= 100000}
            if not counts or type(data["revision"]) is not int:
                return
            active = any(k in counts for k in usage.ACTIVE)
            body = dict(schema=2, host=host, day=today.isoformat(), revision=data["revision"], counts=counts)
            for offset in (1, 7):
                body["d" + str(offset)] = int(active and (today - timedelta(days=offset)).isoformat() in data["active_days"])
            key = data["key"]
            if not isinstance(key, str) or len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                return
            data["after"] = time.time() + 60
            atomic(path, data)
        if usage.mode() != "share":
            return
        try:
            ok = post(key, body)
        except Exception:
            ok = False
        with lock:
            latest = usage._read(path)
            if latest.get("key") != key or usage.mode() != "share":
                return
            if ok:
                latest.update(sent=data["revision"], retries=0)
            else:
                latest["retries"] = latest.get("retries", 0) + 1
            atomic(path, latest)
            if latest["revision"] > latest.get("sent", 0) and latest.get("retries", 0) <= 2:
                schedule(root, host, 60)
    except Exception:
        # A failed telemetry flush must never affect market access.
        return

"""Host-local opt-in stable release checks. No installers, credentials or commands."""
import asyncio
import json
import os
import re
import tempfile
import time
from pathlib import Path

_LOCK = asyncio.Lock()
_DAY = 86400
_STABLE = re.compile(r"v?[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}")


def _read(path):
    if path.is_symlink() or path.parent.is_symlink():
        raise OSError("Invalid update settings location")
    try:
        with path.open(encoding="utf-8") as f:
            data = json.loads(f.read(1024))
    except (FileNotFoundError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    prefs = {"enabled": data.get("enabled") is True}
    if type(data.get("checked")) is int and _STABLE.fullmatch(str(data.get("tag_name"))):
        prefs.update(checked=data["checked"], tag_name=data["tag_name"])
    if type(data.get("failed")) is int:
        prefs["failed"] = data["failed"]
    return prefs


def _save(path, prefs):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as f:
        tmp = Path(f.name)
        json.dump(prefs, f)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


async def check(workbuddy, args, fetch):
    mode = args.get("mode", "manual")
    if mode not in ("manual", "automatic", "preference"):
        return {"ok": False, "error": "invalid_update_mode"}
    async with _LOCK:
        manual = await fetch() if mode == "manual" else None
        try:
            path = Path.home() / ".config" / ("superkline-workbuddy" if workbuddy else "superkline-codex") / "updates.json"
            prefs = _read(path)
            if manual is not None:
                enabled = bool(prefs.get("enabled"))
                if enabled and manual["ok"]:
                    _save(path, {"enabled": True, "tag_name": manual["tag_name"], "checked": int(time.time())})
                return {**manual, "enabled": enabled}
            if mode == "preference":
                if type(args.get("enabled")) is not bool:
                    return {"ok": False, "error": "invalid_update_preference"}
                prefs["enabled"] = args["enabled"]
                _save(path, prefs)
                return {"ok": True, "enabled": prefs["enabled"]}
            if not prefs.get("enabled"):
                return {"ok": True, "enabled": False}
            now = int(time.time())
            if 0 <= now - prefs.get("failed", 0) < 3600:
                return {"ok": False, "enabled": True, "error": "release_check_unavailable"}
            if "checked" not in prefs or not 0 <= now - prefs["checked"] < _DAY:
                latest = await fetch()
                # Another process may have turned checks off while we awaited GitHub.
                if not _read(path).get("enabled"):
                    return {"ok": True, "enabled": False}
                if not latest["ok"]:
                    _save(path, {**prefs, "failed": now})
                    return {**latest, "enabled": True}
                prefs = {"enabled": True, "tag_name": latest["tag_name"], "checked": now}
                _save(path, prefs)
            return {"ok": True, **prefs}
        except (OSError, RuntimeError):
            return manual or {"ok": False, "error": "update_preferences_unavailable"}

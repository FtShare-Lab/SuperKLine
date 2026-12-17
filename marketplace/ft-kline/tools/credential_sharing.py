"""Per-recipient consent for fixed, plugin-owned local files. No secret copies."""
import os
import stat
from pathlib import Path

HOSTS = ("codex", "workbuddy", "dsh")


def credential(host: str) -> Path:
    if host not in HOSTS:
        raise ValueError("Unknown host")
    if host == "dsh" and os.name == "nt":
        local = os.getenv("LOCALAPPDATA") or os.getenv("APPDATA")
        if local:
            return Path(local) / "dsh_kline" / "ftshare-credentials.json"
    try:
        home = Path.home()
    except RuntimeError as exc:
        raise OSError("No local profile for credential sharing") from exc
    base = home / ".config"
    if host == "dsh":
        if os.name == "nt":
            base = home / "AppData/Local"
        return base / "dsh_kline" / "ftshare-credentials.json"
    return base / ("superkline-" + host) / "ftshare.json"


def _private(path: Path) -> bool:
    try:
        parent = path.parent.lstat()
        info = path.lstat()
        return (stat.S_ISDIR(parent.st_mode) and stat.S_ISREG(info.st_mode)
                and info.st_nlink == 1 and info.st_size <= 8192
                and (os.name != "posix" or (info.st_uid == parent.st_uid == os.getuid()
                     and not (info.st_mode & 0o077 or parent.st_mode & 0o022))))
    except OSError:
        return False


def _grant(target: str) -> Path:
    return credential(target).with_name("superkline-share-from")


def source(target: str) -> str:
    try:
        path = _grant(target)
        name = path.read_text(encoding="ascii") if _private(path) else ""
        return name if name in HOSTS and name != target else ""
    except (OSError, UnicodeError):
        return ""


def authorized_file(target: str) -> Path | None:
    name = source(target)
    if name and _private(credential(name)):
        return credential(name)
    return None


def options(target: str) -> dict:
    # Discovery is metadata-only, never follow another grant or a host bridge.
    available = []
    for name in HOSTS:
        try:
            if name != target and _private(credential(name)):
                available.append(name)
        except OSError:
            continue
    return {"from_host": source(target), "available_hosts": available}


def change(target: str, args: dict) -> dict:
    name = args.get("from_host")
    try:
        path = _grant(target)
        if args.get("previous") != source(target) or args.get("confirmed") is not True:
            return {"ok": False, "error": "credential_source_changed"}
        if name == "" and source(target):
            path.unlink()
        elif name in options(target)["available_hosts"] and not source(target):
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            parent = path.parent.lstat()
            if not stat.S_ISDIR(parent.st_mode) or (os.name == "posix" and (
                    parent.st_uid != os.getuid() or parent.st_mode & 0o022)):
                raise OSError
            # Exclusive creation prevents two settings windows replacing consent.
            with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
                stream.write(name)
        else:
            return {"ok": False, "error": "invalid_share_source"}
        return {"ok": True}
    except OSError:
        return {"ok": False, "error": "credential_persist_failed"}

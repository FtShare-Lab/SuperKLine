"""Updates for explicitly managed, standalone MCP installs."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import hmac
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

REPOSITORY = "FtShare-Lab/SuperKLine"
VERSION = r"[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}"
SLOT = re.compile(rf"{VERSION}-[a-z0-9_]+")
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
ENTRIES = {"workbuddy": "run-workbuddy.mjs", "codex": "run-ft-kline.mjs"}
GITHUB_RELEASE_HOSTS = {"api.github.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com"}


class UpdateError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _version(value):
    if not isinstance(value, str) or not re.fullmatch(rf"v?{VERSION}", value):
        raise UpdateError("invalid_release_version")
    return value.removeprefix("v")


def _version_tuple(value):
    return tuple(map(int, _version(value).split(".")))


def _github_url(url):
    parts = urlsplit(url)
    return (parts.scheme == "https" and parts.netloc in GITHUB_RELEASE_HOSTS)


class _GitHubRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _github_url(newurl):
            raise UpdateError("invalid_release_redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, limit):
    if not _github_url(url):
        raise UpdateError("invalid_release_url")
    opener = build_opener(ProxyHandler({}), HTTPSHandler(), _GitHubRedirect())
    try:
        request = Request(url, headers={"User-Agent": "SuperKLine-Updater", "Accept-Encoding": "identity"})
        with opener.open(request, timeout=15) as response:
            data = response.read(limit + 1)
    except (OSError, URLError) as exc:
        raise UpdateError("release_download_failed") from exc
    if len(data) > limit:
        raise UpdateError("release_size_limit")
    return data


def _latest(fetch):
    release = json.loads(fetch(f"https://api.github.com/repos/{REPOSITORY}/releases/latest", 256 * 1024))
    if not isinstance(release, dict) or release.get("draft") is not False or release.get("prerelease") is not False:
        raise UpdateError("no_stable_release")
    return _version(release.get("tag_name")), release["tag_name"]


def _digest_matches(checksum, archive, filename):
    match = re.fullmatch(rb"([0-9a-fA-F]{64}) [ *]" + re.escape(filename.encode("ascii")) + rb"\r?\n?", checksum)
    return match and hmac.compare_digest(match[1].lower().decode("ascii"), hashlib.sha256(archive).hexdigest())


def _unpack(archive, stage):
    seen = set()
    with ZipFile(io.BytesIO(archive)) as package:
        entries = package.infolist()
        if len(entries) > 2048 or sum(item.file_size for item in entries) > MAX_EXPANDED:
            raise UpdateError("release_size_limit")
        for item in entries:
            name = item.filename
            parts = PurePosixPath(name).parts
            mode = stat.S_IFMT(item.external_attr >> 16)
            if (not parts or "/".join(parts) != name or any(
                    part in (".", "..", "/") or part.endswith((".", " ")) or
                    re.search(r'[\\:\x00-\x1f<>|?*"]', part) or
                    re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", part, re.I)
                    for part in parts)
                    or name.casefold() in seen or mode not in (0, stat.S_IFREG) or item.is_dir()):
                raise UpdateError("invalid_release_archive")
            seen.add(name.casefold())
            target = stage.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with package.open(item) as src, target.open("xb") as dest:
                shutil.copyfileobj(src, dest)


def _read_json(path):
    with path.open(encoding="utf-8") as handle:
        return json.loads(handle.read(64 * 1024))


def _save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(data, handle)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def managed_root(host):
    return Path.home() / ".local" / "share" / "superkline-managed" / host


def _slot(root, name):
    if not isinstance(name, str) or not SLOT.fullmatch(name):
        raise UpdateError("invalid_install_state")
    directory = root / "versions" / name
    if directory.is_symlink() or not directory.is_dir():
        raise UpdateError("invalid_install_state")
    return directory


def _state(root):
    if root.resolve() != root or (root / "versions").is_symlink() or (root / "active.json").is_symlink():
        raise UpdateError("invalid_install_state")
    return _read_json(root / "active.json")


def installation(host, package_root):
    try:
        root = managed_root(host)
        if os.environ.get("SUPERKLINE_MANAGED_HOST") != host:
            return None
        state = _state(root)
        if state.get("host") != host:
            return None
        if any(name and _slot(root, name) == package_root for name in (state["current"], state.get("previous"))):
            return root, state
    except (OSError, ValueError, KeyError, UpdateError, AttributeError):
        pass
    return None


@contextmanager
def _locked(root):
    path = root / "updating.lock"
    if path.is_symlink():
        raise UpdateError("invalid_install_state")
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "r+b", buffering=0) as lock:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise UpdateError("update_busy") from exc
        yield


def _probe(stage, node, host, version, *, initial):
    package = _read_json(stage / "package.json")
    if (package.get("name") != "superkline" or package.get("version") != version
            or not (stage / "scripts" / ENTRIES[host]).is_file()
            or not (stage / "codex_runtime/managed_update.py").is_file()):
        raise UpdateError("unexpected_release_package")
    # Compile without running any staged Python code until integrity and the
    # package identity have been established.
    for path in stage.rglob("*.py"):
        compile(path.read_bytes(), str(path), "exec")
    with tempfile.TemporaryDirectory(prefix="superkline-probe-") as home:
        env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP") if key in os.environ}
        env.update(HOME=home, USERPROFILE=home, FT_KLINE_CLIENT="desktop",
                   FT_KLINE_HOST=host, FT_KLINE_WORKBUDDY_CHARTS="", PYTHONUTF8="1")
        chart_probe = subprocess.run(
            [node, "--input-type=module", "-e",
             "import {chartResource} from './scripts/codex-bootstrap.mjs';"
             "if (!chartResource().includes('klineChart')) process.exit(1)"],
            cwd=stage, env=env, capture_output=True, timeout=15, check=False,
        )
        if chart_probe.returncode:
            raise UpdateError("update_preflight_failed")
        if initial:
            return
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "update-probe", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ]
        backend = subprocess.run(
            [sys.executable, "-B", str(stage / "codex_server.py")], cwd=stage, env=env,
            input="\n".join(map(json.dumps, messages)) + "\n", text=True,
            capture_output=True, timeout=25, check=False,
        )
        tools = [tool["name"] for line in backend.stdout.splitlines()
                 for response in [json.loads(line)] if response.get("id") == 2
                 for tool in response.get("result", {}).get("tools", [])]
        if backend.returncode or not {"analyze_kline", "get_chart_context", "ft_kline_app_action"} <= set(tools):
            raise UpdateError("update_preflight_failed")


def _stage(root, state, node, host, target=None, *, fetch=download, probe=_probe):
    version, tag = _latest(fetch)
    if target is not None and version != _version(target):
        raise UpdateError("release_changed")
    if state and _version_tuple(version) <= _version_tuple(state["version"]):
        if version == state["version"]:
            return {"ok": True, "phase": "staged", "version": version}
        raise UpdateError("release_downgrade")
    name = f"ft-kline-v{version}.zip"
    base = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}"
    checksum, archive = fetch(base + ".sha256", 1024), fetch(base, MAX_ARCHIVE)
    if not _digest_matches(checksum, archive, name):
        raise UpdateError("release_checksum_mismatch")
    stage = Path(tempfile.mkdtemp(prefix=version + "-", dir=root / "versions"))
    try:
        _unpack(archive, stage)
        probe(stage, node, host, version, initial=state is None)
        _save(root / "active.json", {"host": host, "node": node, "version": version, "current": stage.name,
                                     "previous": state["current"] if state else None, "pending": bool(state)})
    except (OSError, BadZipFile, SyntaxError, ValueError, TypeError, AttributeError,
            RuntimeError, EOFError, subprocess.SubprocessError, UpdateError) as exc:
        shutil.rmtree(stage, ignore_errors=True)
        if isinstance(exc, UpdateError):
            raise
        raise UpdateError("update_preflight_failed") from exc
    return {"ok": True, "phase": "staged", "version": version}


def update(host, package_root, target):
    try:
        installed = installation(host, package_root)
        if not installed:
            raise UpdateError("update_source_unmanaged")
        root, _ = installed
        with _locked(root):
            located = installation(host, package_root)
            if not located:
                raise UpdateError("update_source_unmanaged")
            _, state = located
            return _stage(root, state, state["node"], host, _version(target))
    except (OSError, ValueError, KeyError, UpdateError) as exc:
        return {"ok": False, "error": exc.code if isinstance(exc, UpdateError) else "update_failed_previous_kept"}


def _record_startup(root, host, slot, failed):
    with _locked(root):
        state = _state(root)
        if state.get("host") != host or state["current"] != slot or not state.get("pending"):
            return
        if failed:
            previous = _slot(root, state.get("previous"))
            state["rolled_back_from"] = state["version"]
            state.update(current=previous.name, previous=slot, version=_version(previous.name.rsplit("-", 1)[0]))
        _save(root / "active.json", {**state, "pending": False})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "run", "rollback", "startup-ready", "startup-failed"))
    parser.add_argument("--host", choices=tuple(ENTRIES), required=True)
    parser.add_argument("--node", default=shutil.which("node"))
    parser.add_argument("--slot")
    args = parser.parse_args()
    root = managed_root(args.host)
    if args.operation == "install":
        if not args.node or not Path(args.node).is_absolute():
            raise UpdateError("node_unavailable")
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.resolve() != root or (root / "versions").is_symlink() or (root / "launcher.py").is_symlink():
            raise UpdateError("invalid_install_state")
        (root / "versions").mkdir(exist_ok=True)
        with _locked(root):
            if (root / "active.json").exists():
                raise UpdateError("already_managed")
            shutil.copyfile(__file__, root / "launcher.py")
            _stage(root, None, args.node, args.host)
        print(json.dumps({"mcpServers": {"superkline": {"type": "stdio", "command": sys.executable,
              "args": [str(root / "launcher.py"), "run", "--host", args.host]}}}))
        return
    if Path(__file__).resolve() != root / "launcher.py":
        raise UpdateError("expected_managed_launcher")
    if args.operation in ("startup-ready", "startup-failed"):
        _record_startup(root, args.host, args.slot, args.operation == "startup-failed")
        return
    if args.operation == "rollback":
        with _locked(root):
            state = _state(root)
            previous = _slot(root, state.get("previous"))
            _save(root / "active.json", {**state, "current": previous.name, "previous": state["current"],
                                        "version": _version(previous.name.rsplit("-", 1)[0]), "pending": False})
        return
    state = _state(root)
    if state["host"] != args.host:
        raise UpdateError("invalid_install_state")
    for name in (state["current"], state.get("previous")):
        try:
            slot = _slot(root, name)
            launcher = slot / "scripts" / ENTRIES[args.host]
            if launcher.is_file():
                env = {k: v for k, v in os.environ.items() if not k.startswith("SUPERKLINE_MANAGED_")}
                env["SUPERKLINE_MANAGED_HOST"] = args.host
                if state.get("pending") and name == state["current"]:
                    env.update(SUPERKLINE_MANAGED_LAUNCHER=__file__, SUPERKLINE_MANAGED_PYTHON=sys.executable,
                               SUPERKLINE_MANAGED_SLOT=name)
                command = [state["node"], str(launcher)]
                if os.name == "nt":
                    # Windows exec starts a new process and exits the launcher.
                    # Keep the host's stdio endpoint alive until Node exits.
                    raise SystemExit(subprocess.call(command, env=env, stdin=sys.stdin,
                                                     stdout=sys.stdout, stderr=sys.stderr))
                os.execve(state["node"], command, env)
        except (OSError, UpdateError):
            continue
    raise UpdateError("managed_install_unavailable")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, UpdateError) as exc:
        print(exc.code if isinstance(exc, UpdateError) else "managed_install_failed", file=sys.stderr)
        sys.exit(1)

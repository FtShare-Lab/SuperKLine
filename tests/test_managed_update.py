import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile

import pytest

from codex_runtime import managed_update as updater


def release(version, *, members=None, invalid_checksum=False):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for path, data in (members if members is not None else {"package.json": "{}"}).items():
            archive.writestr(path, data)
    payload = buffer.getvalue()
    digest = "0" * 64 if invalid_checksum else hashlib.sha256(payload).hexdigest()

    def fetch(url, limit):
        assert updater._github_url(url)
        if url.startswith("https://api.github.com/"):
            return json.dumps(dict(tag_name=f"v{version}", draft=False, prerelease=False)).encode()
        if url.endswith(".sha256"):
            return f"{digest}  ft-kline-v{version}.zip\n".encode()
        assert url.endswith(f"/v{version}/ft-kline-v{version}.zip")
        return payload

    return fetch


@pytest.fixture
def install(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "managed"
    (root / "versions").mkdir(parents=True)
    monkeypatch.setenv("SUPERKLINE_MANAGED_HOST", "workbuddy")
    monkeypatch.setattr(updater, "managed_root", lambda host: root)
    return root


def state(root):
    return updater._state(root)


def test_managed_update_keeps_previous_files_and_rolls_back_unhealthy_start(install):
    root = install

    def probe(stage, node, host, version, *, initial):
        assert (stage / "package.json").is_file()
        assert host == "workbuddy"

    assert updater._stage(root, None, "/test/node", "workbuddy", fetch=release("0.8.2"), probe=probe)["ok"]
    old = state(root)
    assert updater.installation("workbuddy", root / "versions" / old["current"])
    assert updater.update("workbuddy", root, "0.8.3") == {"ok": False, "error": "update_source_unmanaged"}

    ready = updater._stage(root, old, "/test/node", "workbuddy", "0.8.3", fetch=release("0.8.3"), probe=probe)
    staged = state(root)
    assert ready == {"ok": True, "phase": "staged", "version": "0.8.3"}
    assert staged["previous"] == old["current"] and staged["pending"]
    assert (root / "versions" / old["current"] / "package.json").read_text() == "{}"

    # A delayed failure from the old runtime cannot roll back a newer slot.
    updater._record_startup(root, "workbuddy", old["current"], True)
    assert state(root) == staged
    updater._record_startup(root, "workbuddy", staged["current"], True)
    assert state(root)["current"] == old["current"]
    assert state(root)["version"] == "0.8.2"
    assert not state(root)["pending"]


def test_checksum_preflight_and_unsafe_members_leave_active_slot_unchanged(install):
    root = install
    base = {"current": "0.8.2-previous", "node": "/test/node", "host": "workbuddy", "version": "0.8.2"}
    updater._save(root / "active.json", base)

    def reject(stage, node, host, version, *, initial):
        raise updater.UpdateError("update_preflight_failed")

    for source, expected in [
        (release("0.8.3", invalid_checksum=True), "release_checksum_mismatch"),
        (release("0.8.3", members={"../escape": "bad"}), "invalid_release_archive"),
        (release("0.8.3"), "update_preflight_failed"),
    ]:
        with pytest.raises(updater.UpdateError, match=expected):
            updater._stage(root, base, "/test/node", "workbuddy", "0.8.3", fetch=source, probe=reject)
        assert state(root) == base
        assert list((root / "versions").iterdir()) == []
    assert not (root / "versions" / "escape").exists()
    with pytest.raises(updater.UpdateError, match="release_changed"):
        updater._stage(root, base, "/test/node", "workbuddy", "0.8.3", fetch=release("0.8.4"))
    with pytest.raises(updater.UpdateError, match="release_downgrade"):
        updater._stage(root, base, "/test/node", "workbuddy", "0.8.1", fetch=release("0.8.1"))


def test_update_locks_release_on_scope_exit(install):
    with updater._locked(install):
        with pytest.raises(updater.UpdateError, match="update_busy"):
            with updater._locked(install):
                pass
    with updater._locked(install):
        pass


def test_failed_real_launcher_start_selects_previous_release(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to run the MCP launcher")
    home = tmp_path.resolve()
    root = home / ".local/share/superkline-managed/workbuddy"
    old = root / "versions/0.8.2-old"
    new = root / "versions/0.8.3-new"
    old.mkdir(parents=True)
    (new / "scripts").mkdir(parents=True)
    shutil.copyfile(updater.__file__, root / "launcher.py")
    updater._save(root / "active.json", {"host":"workbuddy", "node":node,
                  "version":"0.8.3", "current":new.name, "previous":old.name, "pending":True})
    bootstrap = (Path(__file__).resolve().parents[1] / "scripts/codex-bootstrap.mjs").as_uri()
    (new / "scripts/run-workbuddy.mjs").write_text(
        f'import {{serve}} from {json.dumps(bootstrap)}; serve({{args:["-e", "process.exit(7)"]}});',
        encoding="utf-8",
    )
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP") if key in os.environ}
    env.update(HOME=str(home), USERPROFILE=str(home))
    diagnostics = tmp_path / "launcher.stderr"
    with diagnostics.open("w", encoding="utf-8") as stderr, subprocess.Popen(
        [sys.executable, str(root / "launcher.py"), "run", "--host", "workbuddy"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=stderr, env=env, text=True,
    ) as process:
        try:
            process.stdin.write(json.dumps({"jsonrpc":"2.0", "id":1, "method":"initialize", "params":{}}) + "\n")
            process.stdin.flush()
            deadline = time.monotonic() + 8
            while state(root)["current"] != old.name and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.05)
            assert state(root)["current"] == old.name, diagnostics.read_text(encoding="utf-8", errors="replace")
            assert state(root)["rolled_back_from"] == "0.8.3"
            assert process.poll() is None, "The launcher must keep the MCP connection open until the host disconnects."
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.terminate()

import itertools
import os
import secrets

import pytest

from tools import credential_sharing as share, fetch


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    for key in ("HOME", "USERPROFILE", "LOCALAPPDATA"):
        monkeypatch.setenv(key, str(tmp_path))
    for key in ("FTSHARE_API_KEY", "FTSHARE_API_KEY_FILE", "DSH_KLINE_SETTINGS_KEY_FILE", "FT_KLINE_CODEX_MEMORY_ONLY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(fetch, "_FTSHARE_RUNTIME_CREDENTIAL_SOURCE", None)
    monkeypatch.setattr(fetch, "_FTSHARE_RUNTIME_FILE_KEY", None)


@pytest.mark.parametrize("owner,target", list(itertools.permutations(share.HOSTS, 2)))
def test_consent_and_rotation(isolated, owner, target, monkeypatch):
    import codex_server as server
    monkeypatch.setattr(server, "WORKBUDDY", target == "workbuddy")
    monkeypatch.setattr(server, "SHARE_TARGET", target)
    monkeypatch.delenv("FT_KLINE_CODEX_MEMORY_ONLY", raising=False)
    def choice():
        if target == "dsh":
            fetch._refresh_persisted_ftshare_key()
            return os.getenv("FTSHARE_API_KEY", ""), fetch._ftshare_credential_source()
        return server._credential_choice()

    path = share.credential(owner)
    key = secrets.token_hex()
    fetch._write_private_ftshare_file(path, key)
    assert share.options(target) == {"available_hosts": [owner], "from_host": ""}
    assert choice() == ("", "none")
    args = dict(from_host=owner, previous="")
    assert not share.change(target, args)["ok"]
    assert share.change(target, dict(args, confirmed=True))["ok"]
    assert choice() == (key, "shared")
    assert share._grant(target).read_text() == owner
    key = secrets.token_hex()
    fetch._write_private_ftshare_file(path, key)
    assert choice() == (key, "shared")
    local = share.credential(target)
    fetch._write_private_ftshare_file(local, "local-test")
    assert choice()[0] == "local-test"
    local.unlink()
    assert choice() == (key, "shared")
    assert not share.change(target, dict(previous="", confirmed=True, from_host=""))["ok"]
    assert share.change(target, dict(previous=owner, confirmed=True, from_host=""))["ok"]
    assert choice() == ("", "none")
    assert path.exists()


def test_reject_invalid_sources(isolated, tmp_path):
    for name in ("codex", "../workbuddy", "settings_bridge", "", None):
        assert not share.change("codex", dict(previous="", confirmed=True, from_host=name))["ok"]
    if os.name == "posix":
        file = share.credential("workbuddy")
        file.parent.mkdir(parents=True)
        file.touch(mode=0o644)
        assert not share.options("codex")["available_hosts"]
        file.unlink()
        file.symlink_to(tmp_path / "outside")
        assert not share.options("codex")["available_hosts"]


def test_no_home_profile_does_not_break_explicit_file(isolated, tmp_path, monkeypatch):
    from pathlib import Path
    from chart_service import _tool_dispatch

    def missing_home(cls):
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setenv("FTSHARE_API_KEY_FILE", str(tmp_path / "external.json"))
    monkeypatch.setattr(Path, "home", classmethod(missing_home))
    status = _tool_dispatch("data_source_status", {})
    assert status["ok"] and status["sharing"] == {"from_host": "", "available_hosts": []}
    assert not share.change("dsh", dict(previous="", confirmed=True, from_host="codex"))["ok"]

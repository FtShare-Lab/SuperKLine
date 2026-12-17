"""The App can compare stable tags but cannot choose a download URL."""
import asyncio

import httpx
import pytest


@pytest.mark.parametrize("tag,pre,draft,ok", [
    ("v0.10.2", False, False, True),
    ("0.11.0", False, False, True),
    ("v0.10.2", True, False, False),
    ("v0.10.2", False, True, False),
    ("v1.2.3-beta", False, False, False),
    ("https://example.invalid", False, False, False),
])
def test_check_release_returns_only_stable_tags(monkeypatch, tag, pre, draft, ok):
    import codex_server

    async def get(client, url):
        assert url == "https://api.github.com/repos/FtShare-Lab/SuperKLine/releases/latest"
        assert not client.follow_redirects and not client.trust_env
        return httpx.Response(200, request=httpx.Request("GET", url),
                              json={"tag_name": tag, "prerelease": pre, "draft": draft, "body": "ignored"})

    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    result = asyncio.run(codex_server._latest_release())
    assert result == ({"ok": True, "tag_name": tag} if ok else {"ok": False, "error": "release_check_unavailable"})


def test_opt_in_daily_host_cache_and_manual_override(tmp_path, monkeypatch):
    from pathlib import Path
    from codex_runtime import release_checks as updates
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    calls = []

    async def fetch():
        calls.append(1)
        return {"ok": True, "tag_name": f"v0.9.{len(calls)}"}

    async def exercise():
        auto = {"mode": "automatic"}
        assert not (await updates.check(True, auto, fetch))["enabled"]
        assert not calls
        await updates.check(True, {"mode":"preference", "enabled":True}, fetch)
        first, second = await asyncio.gather(updates.check(True, auto, fetch), updates.check(True, auto, fetch))
        assert first == second and first["tag_name"] == "v0.9.1"
        assert not (await updates.check(False, auto, fetch))["enabled"]
        assert len(calls) == 1
        await updates.check(True, {}, fetch)
        assert (await updates.check(True, auto, fetch))["tag_name"] == "v0.9.2"
        assert len(calls) == 2
        monkeypatch.setattr(updates.time, "time", lambda: first["checked"]+86500)
        await updates.check(True, auto, fetch)
        assert len(calls) == 3
        await updates.check(True, {"mode":"preference", "enabled":False}, fetch)
        assert not (await updates.check(True, auto, fetch))["enabled"]
        assert len(calls) == 3

    asyncio.run(exercise())

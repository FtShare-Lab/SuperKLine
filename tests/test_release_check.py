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

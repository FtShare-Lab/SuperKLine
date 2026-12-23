import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import socket
import threading
import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
import requests

from core import ftai_oauth as auth
from tools import fetch


class Vault:
    def __init__(self):
        self.items = {}

    def set_password(self, service, account, value):
        self.items[service, account] = value

    def get_password(self, service, account):
        return self.items.get((service, account))

    def delete_password(self, service, account):
        del self.items[service, account]


@pytest.fixture
def vault(tmp_path, monkeypatch):
    memory = Vault()
    monkeypatch.setattr(auth, "_vault", lambda: memory)
    monkeypatch.setattr(auth, "_dir", lambda: tmp_path / auth._host())
    for var in ["FT_KLINE_CODEX_MEMORY_ONLY", "FT_KLINE_HOST", "FTSHARE_API_KEY"]:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(auth, "_phase", "idle")
    monkeypatch.setattr(auth, "_pending", None)
    monkeypatch.setattr(auth, "_session", None)
    monkeypatch.setattr(auth, "_post", lambda *a, **kw: pytest.fail("Unexpected network"))
    return memory


def response(**data):
    return SimpleNamespace(status_code=200, json=lambda: data)


def record():
    return dict(access_token="fake-access", refresh_token="fake-refresh", expires=time.time()+500,
                client_id="test-client")


@pytest.mark.parametrize(("operation", "expected_prompt"), [
    ("login", "consent"),
    ("switch", "login consent"),
])
def test_browser_callback_pkce_no_credentials_in_status(vault, monkeypatch, operation, expected_prompt):
    params = {}
    if operation == "switch":
        with auth._lock():
            auth._save(dict(record(), access_token="previous-access", refresh_token="previous-refresh"))

    def post(route, **kw):
        if route == "revoke":
            return response()
        if route == "register":
            req = kw["json"]
            assert req["scope"] == "basic" and req["token_endpoint_auth_method"] == "none"
            return response(**req, client_id="test-client")
        assert route == "token"
        data = kw["data"]
        assert data["resource"] == auth.RESOURCE and data["code"] == "test-code"
        digest = hashlib.sha256(data["code_verifier"].encode()).digest()
        assert base64.urlsafe_b64encode(digest).decode().rstrip("=") == params["code_challenge"][0]
        return response(**record(), expires_in=7200, token_type="Bearer")

    opened = threading.Event()
    workers = []
    login = auth._login

    def tracked_login(*args):
        workers.append(threading.current_thread())
        login(*args)

    def browser(url):
        params.update(parse_qs(urlsplit(url).query))
        params["endpoint"] = url.split("?")[0]
        opened.set()
        return True

    # A numeric loopback redirect must work without a DNS resolver.
    monkeypatch.setattr(socket, "getfqdn", lambda *_: pytest.fail("Unexpected reverse DNS"))
    monkeypatch.setattr(auth, "_post", post)
    monkeypatch.setattr(auth, "_login", tracked_login)
    monkeypatch.setattr(auth.webbrowser, "open", browser)
    assert auth.action(operation, "oauth_welcome")["phase"] == "pending"
    try:
        assert opened.wait(5), "OAuth browser did not open"
        assert params["endpoint"] == auth.ISSUER + "/oauth2/authorize"
        assert params["prompt"] == [expected_prompt]
        assert params["utm_source"] == ["dsh_kline"]
        assert params["utm_medium"] == ["AI"]
        assert params["utm_campaign"] == [auth._host()]
        assert {k for k in params if k.startswith("utm_")} == {"utm_source", "utm_medium", "utm_campaign"}
        assert params["code_challenge_method"] == ["S256"]
        target = params["redirect_uri"][0]
        assert target.startswith("http://127.0.0.1:")
        with requests.Session() as c:
            c.trust_env = False
            for state, issuer, status in [("wrong", auth.ISSUER, 400),
                                          (params["state"][0], "https://example.org", 400),
                                          (params["state"][0], auth.ISSUER, 200)]:
                q = urlencode(dict(code="test-code", state=state, iss=issuer))
                assert c.get(target+"?"+q, timeout=3).status_code == status
        workers[0].join(5)
        assert not workers[0].is_alive()
    finally:
        if auth._pending is not None:
            auth.action("cancel")
            if workers:
                workers[0].join(5)
    assert auth.action("status") == dict(ok=True, connected=True, persistent=True, phase="idle")
    assert auth.access_token() == "fake-access"
    assert "fake-" not in json.dumps(fetch.ftshare_status())


def test_single_refresh_rotation_and_logout(vault, monkeypatch):
    calls = []
    revoked = threading.Event()
    def post(route, data):
        if route == "revoke":
            if data["token_type_hint"] == "access_token":
                revoked.set()
            return response()
        calls.append(data)
        assert data["refresh_token"] == "fake-refresh"
        return response(access_token="next", refresh_token="rotated", token_type="Bearer", expires_in=7000)
    monkeypatch.setattr(auth, "_post", post)
    with auth._lock():
        auth._save(dict(record(), expires=time.time()+10))
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(lambda _: auth.access_token(), range(6))) == ["next"]*6
    assert len(calls) == 1 and auth._read()["refresh_token"] == "rotated"
    assert not auth.action("logout")["connected"]
    assert revoked.wait(2) and not vault.items


def test_invalid_grant_requires_login(vault, monkeypatch):
    with auth._lock():
        auth._save(dict(record(), expires=1))
    monkeypatch.setattr(auth, "_post", lambda *a, **kw: SimpleNamespace(status_code=400, json=lambda: {"error":"invalid_grant"}))
    assert auth.access_token() is None
    assert not auth.signed_in() and auth.status()["phase"] == "expired"


def test_no_plaintext_fallback(vault, monkeypatch):
    monkeypatch.setattr(auth, "_vault", lambda: None)
    with auth._lock():
        auth._save(record())
    assert auth.access_token() == "fake-access"
    assert not auth.status()["persistent"]
    assert all(b"fake-access" not in p.read_bytes() for p in auth._dir().iterdir())


def test_host_isolation_and_key_priority(vault, monkeypatch):
    import ftshare
    monkeypatch.setattr(fetch, "_refresh_persisted_ftshare_key", lambda: None)
    monkeypatch.setattr(ftshare, "get_base_url", lambda: auth.RESOURCE)
    for host in ["dsh", "codex", "workbuddy"]:
        monkeypatch.setenv("FT_KLINE_HOST",host)
        monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "0" if host == "dsh" else "1")
        assert auth._host() == host and not auth.signed_in()
        with auth._lock():
            auth._save(dict(record(), access_token="fake-"+host))
        api = fetch._ftshare_market_api(3)
        assert api.headers == {"Authorization":"Bearer fake-"+host}
        assert api.session.max_redirects == 0
        assert not os.environ.get("FTSHARE_API_KEY")
    assert len(vault.items) == 3
    monkeypatch.setattr(ftshare, "get_base_url", lambda: "https://example.org/")
    with pytest.raises(RuntimeError):
        fetch._ftshare_market_api(3)
    monkeypatch.setenv("FTSHARE_API_KEY", "k"*32)
    assert fetch._ftshare_market_api(3).headers == {"FTSHARE_API_KEY":"k"*32}


def test_missing_macos_default_keychain_skips_write(tmp_path, monkeypatch):
    import subprocess
    import sys
    checks = []

    def missing(args, **kwargs):
        checks.append(args)
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(auth, "_dir", lambda: tmp_path / "isolated")
    monkeypatch.setattr(auth, "_session", None)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(subprocess, "run", missing)
    with auth._lock():
        auth._save(record())
    assert checks == [["/usr/bin/security", "default-keychain", "-d", "user"]]
    assert auth.access_token() == "fake-access"
    assert not auth.status()["persistent"]

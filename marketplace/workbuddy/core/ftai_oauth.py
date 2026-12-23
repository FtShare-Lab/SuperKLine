"""Desktop FtAi sign-in. Only status crosses the chart bridge."""
from __future__ import annotations
from core.usage_metrics import record as record_usage

import base64
import hashlib
import json
import os
from pathlib import Path
from socketserver import TCPServer
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

ISSUER = "https://account.ft.tech"
RESOURCE = "https://ftai.chat/ftshare-gateway/"
_guard = threading.RLock()
_phase = "idle"
_pending = None
_session = None


def _host():
    if os.getenv("FT_KLINE_HOST") == "workbuddy":
        return "workbuddy"
    return "codex" if os.getenv("FT_KLINE_CODEX_MEMORY_ONLY") == "1" else "dsh"


def _dir():
    return Path.home() / ".config" / ("superkline-" + _host()) / "oauth"


def _marker():
    return _dir() / "signed-in"


def _lock():
    from filelock import FileLock
    root = _dir()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or root.parent.is_symlink() or _marker().is_symlink() or (
            os.name == "posix" and (root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077)):
        raise OSError("Unsafe sign-in directory")
    return FileLock(str(root / "session.lock"), timeout=15)


def _vault():
    # Never fall back to a plaintext keyring or load user-selected third-party backends.
    if sys.platform == "darwin":
        import subprocess
        # SecItemAdd may otherwise offer to reset the user's default keychain
        # under a sandboxed HOME. A missing vault is a session-only login.
        subprocess.run(["/usr/bin/security", "default-keychain", "-d", "user"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, check=True)
        from keyring.backends.macOS import Keyring
    elif sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring as Keyring
    else:
        from keyring.backends.SecretService import Keyring
    return Keyring()


def _service():
    # Separate profiles can have different HOME roots but share an OS credential vault.
    profile = hashlib.sha256(os.fsencode(_dir())).hexdigest()[:16]
    return f"Super K-Line / FtAi / {_host()} / {profile}"


def _read():
    if _session is not None:
        return _session
    if _marker().exists():
        raw = _vault().get_password(_service(), "oauth")
        if raw:
            return json.loads(raw)
        _marker().unlink(missing_ok=True)
    return None


def _save(record):
    global _session
    try:
        _vault().set_password(_service(), "oauth", json.dumps(record))
        _marker().touch(mode=0o600)
        _session = None
    except Exception:
        _marker().unlink(missing_ok=True)
        _session = record


def _remove():
    global _session
    if _marker().exists():
        _vault().delete_password(_service(), "oauth")
        _marker().unlink(missing_ok=True)
    _session = None


def _persistent():
    try:
        return _session is None and _marker().is_file()
    except (RuntimeError, OSError):
        # Service accounts without a profile can still use explicit API keys.
        return False


def signed_in():
    return _session is not None or _persistent()


def _post(route, **kwargs):
    import requests
    with requests.Session() as client:
        client.trust_env = False
        return client.post(ISSUER + "/oauth2/" + route, timeout=10, allow_redirects=False, **kwargs)


def _revoke(record):
    if not record:
        return
    for field in ("refresh_token", "access_token"):
        if record.get(field):
            try:
                _post("revoke", data=dict(client_id=record["client_id"], token=record[field],
                                          token_type_hint=field))
            except Exception:
                pass  # Local sign-out must work offline.


def _record(response, client_id, previous=None):
    if response.status_code != 200:
        raise ValueError("FtAi token exchange failed")
    data = response.json()
    if str(data.get("token_type")).lower() != "bearer" or not data.get("access_token"):
        raise ValueError("Unexpected FtAi response")
    return dict(client_id=client_id, access_token=data["access_token"],
                refresh_token=data.get("refresh_token") or (previous or {}).get("refresh_token"),
                expires=time.time() + int(data["expires_in"]))


def access_token():
    """Serialize rotation across desktop processes. Do not silently replay failed requests."""
    global _phase
    if not signed_in():
        return None
    try:
        with _guard, _lock():
            record = _read()
            if not record:
                return None
            if record["expires"] <= time.time() + 90:
                if not record.get("refresh_token"):
                    _remove()
                    _phase = "expired"
                    return None
                response = _post("token", data=dict(grant_type="refresh_token", resource=RESOURCE,
                                                     client_id=record["client_id"], refresh_token=record["refresh_token"]))
                if response.status_code in (400, 401) and response.json().get("error") == "invalid_grant":
                    _remove()
                    _phase = "expired"
                    return None
                record = _record(response, record["client_id"], record)
                _save(record)
            return record["access_token"]
    except Exception:
        raise RuntimeError("FtAi sign-in unavailable. Check the network or sign in again.") from None


class _LoopbackServer(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer resolves the hostname on bind. Reverse DNS can stall
        # before browser launch, and our redirect always uses numeric IPv4.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


class _Callback(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log a callback URL or a code.

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def do_GET(self):
        server = self.server
        url = urlsplit(self.path)
        fields = parse_qs(url.query, keep_blank_values=True)
        if (self.headers.get("Host") != server.host or url.path != "/callback" or url.netloc
                or fields.get("iss", [ISSUER]) != [ISSUER] or len(fields.get("state", [])) != 1
                or not secrets.compare_digest(fields["state"][0].encode(), server.state.encode())):
            return self.send_error(400, "Invalid callback")
        codes = fields.get("code", [])
        with server.guard:
            if server.done.is_set():
                return self.send_error(409)
            server.code = codes[0] if len(codes) == 1 and "error" not in fields else None
            server.done.set()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write("请返回 Super K-Line 查看登录结果。Return to Super K-Line.".encode())


def _authorize(cancel, *, switching: bool):
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    with _LoopbackServer(("127.0.0.1", 0), _Callback) as server:
        server.host = f"127.0.0.1:{server.server_port}"
        server.state = secrets.token_urlsafe(32)
        server.done, server.guard, server.timeout = threading.Event(), threading.Lock(), 0.3
        callback = "http://" + server.host + "/callback"
        response = _post("register", json=dict(client_name="Super K-Line", redirect_uris=[callback],
                         grant_types=["authorization_code", "refresh_token"], response_types=["code"],
                         token_endpoint_auth_method="none", scope="basic"))
        if response.status_code not in (200, 201):
            raise ValueError("Registration failed")
        client = response.json()
        if (client.get("redirect_uris") != [callback] or client.get("token_endpoint_auth_method") != "none"
                or not client.get("client_id") or "client_secret" in client):
            raise ValueError("Unexpected client registration")
        params = dict(client_id=client["client_id"], redirect_uri=callback, resource=RESOURCE)
        # Let FtAi reuse its browser session unless the user chose to switch accounts.
        prompt = "login consent" if switching else "consent"
        query = urlencode(dict(params, response_type="code", scope="basic", state=server.state,
                               prompt=prompt, code_challenge_method="S256", code_challenge=challenge,
                               utm_source="dsh_kline", utm_medium="AI", utm_campaign=_host()))
        if cancel.is_set():
            return None
        if not webbrowser.open(ISSUER + "/oauth2/authorize?" + query):
            raise RuntimeError("No browser")
        record_usage("oauth_browser")
        deadline = time.monotonic() + 300
        while not server.done.is_set():
            if cancel.is_set() or time.monotonic() >= deadline:
                return None
            server.handle_request()
        if cancel.is_set() or not server.code:
            return None
        response = _post("token", data=dict(params, grant_type="authorization_code",
                                            code_verifier=verifier, code=server.code))
        return _record(response, client["client_id"])


def _login(cancel, switching):
    global _phase, _pending
    record = None
    try:
        record = _authorize(cancel, switching=switching)
        authorized = bool(record)
        with _guard:
            if cancel is not _pending:
                return
            if record:
                with _lock():
                    old = _read()
                    if bool(old) != switching:
                        raise RuntimeError("Sign-in state changed")
                    if old:
                        _remove()
                    _save(record)
                    record = old
                from tools.fetch import clear_provider_caches
                clear_provider_caches()
            _phase = "idle" if not cancel.is_set() and signed_in() and authorized else "cancelled"
            if _phase == "idle":
                record_usage("oauth_ok")
    except Exception:
        with _guard:
            if cancel is _pending:
                _phase = "failed"
                record_usage("oauth_fail")
    finally:
        with _guard:
            if cancel is _pending:
                _pending = None
        _revoke(record)


def status():
    return {"connected": signed_in(), "persistent": _persistent(),
            "phase": _phase}


def action(operation, entry=None):
    global _pending, _phase
    if operation == "status":
        return {"ok": True, **status()}
    with _guard:
        if operation in ("login", "switch"):
            switching = operation == "switch"
            if signed_in() == switching and _pending is None:
                _pending = threading.Event()
                _phase = "pending"
                record_usage("oauth_start")
                if entry not in ("oauth_welcome", "oauth_settings", "oauth_header"):
                    entry = "oauth_settings"
                record_usage(entry)
                threading.Thread(target=_login, args=(_pending, switching), daemon=True).start()
        elif operation in ("logout", "cancel"):
            if _pending:
                record_usage("oauth_cancel")
                _pending.set()
                _pending = None
            _phase = "idle"
            if operation == "logout" and signed_in():
                try:
                    with _lock():
                        old = _read()
                        _remove()
                except Exception:
                    return {"ok": False, "error": "credential_store_unavailable"}
                from tools.fetch import clear_provider_caches
                clear_provider_caches()
                threading.Thread(target=_revoke, args=(old,), daemon=True).start()
        else:
            return {"ok": False, "error": "invalid_arguments"}
        return {"ok": True, **status()}

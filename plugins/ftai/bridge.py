"""Private pipe between FtAi's plugin service and the Super K-Line tool dispatcher."""
import hashlib
import json
import os
import sys
from pathlib import Path

os.umask(0o077)
output = sys.stdout
sys.stdout = sys.stderr
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import ftai_oauth
from tools import fetch
from chart_service import _tool_dispatch

# Explicit credentials stay in this host's profile. A delegated token lives for
# one dispatch only, never enters the key store or the OAuth refresh/logout flow.
ftai_oauth._host = lambda: "ftai-desktop"
signed_in = ftai_oauth.signed_in
access_token = ftai_oauth.access_token
token = ""
fingerprint = None
host_auth_seen = False
ftai_oauth.signed_in = lambda: bool(token) or signed_in()
ftai_oauth.access_token = lambda: token or access_token()

MARKET = set("""fetch_candles fetch_comparison_candles fetch_security_workspace
ftai_pattern_view fetch_pattern_annotations fetch_pattern_image fetch_market_pulse fetch_market_board_detail fetch_security_intelligence market_ticker
symbol_directory search_symbols test_ftshare_connection analyze_kline analyze_key_levels scan_kline""".split())
LOCAL = set("""calculate_chart_indicators calc_range ftai_oauth configure_ftshare
data_source_status usage_events watchlist_get watchlist_save watchlist_read_v1 price_alerts
drawing_templates workbench_run_ta workbench_run_chart_function""".split())


def send(obj):
    print(json.dumps(obj, allow_nan=False, ensure_ascii=False), file=output, flush=True)


def dispatch(request):
    global token, fingerprint, host_auth_seen
    name, args = request["name"], request["args"]
    if name == "runtime_status":
        return {"ok": True, "runtime": {"python": {"version": sys.version.split()[0]}, "dependencies": "ready"}}
    if not isinstance(args, dict) or name not in MARKET | LOCAL:
        return {"ok": False, "message": "FtAi 暂不支持此操作"}
    if name in MARKET:
        source = fetch._ftshare_credential_source()
        if source == "none":
            if name == "fetch_pattern_annotations" and not args.get("record"):
                return {"ok": False, "error": "auth_required"}
            send({"needSubscription": True})
            token = json.loads(sys.stdin.readline()).get("token", "")
            if not token and name in {"ftai_pattern_view", "fetch_pattern_annotations"}:
                return {"ok": False, "error": "auth_required"}
        identity = hashlib.sha256(token.encode()).digest() if token else source
        if identity != fingerprint:
            fetch.clear_provider_caches()
            fingerprint = identity
    if token and not host_auth_seen:
        from core.usage_metrics import record
        record("ftai_host_auth")
        host_auth_seen = True
    if name == "ftai_pattern_view":
        query = dict(args)
        indicators = query.pop("indicator_settings", None)
        result = _tool_dispatch("fetch_pattern_annotations", query)
        if result.get("ok") and result.get("records"):
            result["preview"] = _tool_dispatch("fetch_pattern_annotations", {
                **query, "record": result["records"][0], "indicator_settings": indicators,
            })
        return result
    result = _tool_dispatch(name, args)
    if name == "data_source_status":
        result.pop("sharing", None)
    return result


if __name__ == "__main__":
    for line in sys.stdin:
        try:
            result = dispatch(json.loads(line))
            # Never send the host credential back to the web view, even in a
            # provider exception. Route diagnostics are status-only.
            text = json.dumps(result, allow_nan=False, ensure_ascii=False)
            if token and token in text:
                raise ValueError()
            print(text, file=output, flush=True)
        except Exception:
            send({"ok": False, "message": "本机图表服务处理失败"})
        finally:
            token = ""
            line = None

from datetime import date, timedelta
import json
import pytest
from core import usage_metrics as metrics


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setattr(metrics, "_root", lambda: tmp_path / "data")
    monkeypatch.setenv("SUPERKLINE_METRICS", "local")
    monkeypatch.delenv("FT_KLINE_HOST", raising=False)
    monkeypatch.delenv("FT_KLINE_CODEX_MEMORY_ONLY", raising=False)
    return tmp_path / "data"


def test_metrics_off(local, monkeypatch):
    metrics.record("arbitrary text")
    monkeypatch.setenv("SUPERKLINE_METRICS", "off")
    metrics.record("chart")
    assert not local.exists()


def test_host_activity_and_permissions(local, monkeypatch):
    for event in ["history_denied", "oauth_ok", "public", "news_denied"]:
        metrics.record(event)
    assert metrics.snapshot()["rows"][0]["active"] == 0
    assert metrics.snapshot()["rows"][0]["level"] == "unknown"
    metrics.record("chart")
    metrics.record("chart")
    metrics.record("daily")
    monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "1")
    metrics.record("draw")
    metrics.record("history")
    metrics.record("news")
    monkeypatch.setenv("FT_KLINE_HOST", "workbuddy")
    metrics.record("scan")
    metrics.record("realtime")
    metrics.record("history")
    rows = metrics.snapshot()["rows"]
    assert [(r["host"], r["active"], r["level"]) for r in rows] == [
        ("dsh", 1, "daily"), ("codex", 1, "news"), ("workbuddy", 1, "realtime")]
    assert rows[0]["counts"]["chart"] == 2


def test_expiry_and_storage_failure(local, monkeypatch):
    today = date.today()
    monkeypatch.setattr(metrics, "_today", lambda: today - timedelta(days=30))
    metrics.record("chart")
    monkeypatch.setattr(metrics, "_today", lambda: today)
    metrics.record("draw")
    assert len(json.loads((local / "dsh.json").read_text())) == 1
    monkeypatch.setattr(metrics, "_root", lambda: local / "dsh.json")
    metrics.record("scan")


def test_ui_bounded_events_and_first_visible(local, monkeypatch):
    monkeypatch.setenv("SUPERKLINE_METRICS", "off")
    metrics.record_ui(["pattern_query"])
    assert not local.exists()
    monkeypatch.setenv("SUPERKLINE_METRICS", "local")
    for invalid in [None, {}, ["chart_attempt", "oauth_ok"], ["oauth_header"], ["ref_unknown"], [{}], ["draw_ui"] * 33]:
        assert not metrics.record_ui(invalid)["ok"]
    assert not local.exists()
    for _ in range(2):
        metrics.record_ui(["chart_attempt", "open_ui", "chart_visible", "visible_ui", "ref_pattern"])
    row, = metrics.snapshot()["rows"]
    assert row["active"] == 1
    assert row["counts"] == dict(chart_attempt=2, open_ui=2, chart_visible=2, visible_ui=2,
                                 first_attempt=1, first_visible=1, ref_pattern=2)


def test_ftai_home_export(local, monkeypatch):
    from core.referral import ftshare_referral_url
    with monkeypatch.context() as m:
        m.setenv("FT_KLINE_HOST", "ftai-desktop")
        m.setattr(metrics, "_root", lambda: local.parent / "superkline-ftai/profile/.config/superkline-metrics")
        metrics.record("ftai_host_auth")
        metrics.record_ui(["pattern_denied", "ref_pattern"])
        assert ftshare_referral_url("https://ftai.chat/", campaign=metrics.host()).endswith("utm_campaign=ftai-desktop")
    row, = metrics.snapshot()["rows"]
    assert row["host"] == "ftai-desktop" and row["active"] == 0
    assert row["counts"] == {"ftai_host_auth": 1, "pattern_denied": 1, "ref_pattern": 1}


def test_mcp_counts_are_disjoint_from_product_events(local, monkeypatch):
    import asyncio
    from types import SimpleNamespace

    @metrics.track_tool("rows")
    async def action(*, data_source):
        if data_source == "invalid":
            raise ValueError("no payload in metrics")
        return SimpleNamespace(isError=data_source == "failed")

    async def exercise():
        await action(data_source="ftshare-mcp")
        await action(data_source="failed")
        with pytest.raises(ValueError):
            await action(data_source="invalid")

    times = iter([0, 4, 5, 6, 7, 8])
    monkeypatch.setattr(metrics, "time", SimpleNamespace(monotonic=lambda: next(times)))
    asyncio.run(exercise())
    row, = metrics.snapshot()["rows"]
    assert row["active"] == 0
    assert row["counts"] == {"mcp_rows": 3, "mcp_reuse": 1, "mcp_slow": 1, "mcp_failed": 2}
    assert not metrics.record_ui(["mcp_analyze"])["ok"]


def test_observe_official_sdk_access_only(local, monkeypatch):
    import ftshare
    from ftshare.base import ENDPOINTS
    from requests import Response
    from unittest.mock import patch
    from tools import fetch

    assert set(metrics._TIER_EVENT) <= {e.path for e in ENDPOINTS.values()}
    monkeypatch.setenv("FT_KLINE_HOST", "ftai-desktop")
    monkeypatch.setenv("SUPERKLINE_GATEWAY_UTM", "0")
    monkeypatch.setenv("FTSHARE_API_KEY", "")
    monkeypatch.setattr(ftshare, "BASE_URL", fetch.FTSHARE_GATEWAY_BASE_URL)
    with patch("tools.fetch._refresh_persisted_ftshare_key"), patch("tools.fetch.ftai_oauth.signed_in", return_value=False):
        client = fetch._ftshare_market_api(timeout=3)
    assert not client.session.params
    response = Response()
    response.status_code = 200
    response._content = b'{"code":200,"data":{"records":[{"item":"private"}]}}'
    with patch.object(client.session, "send", return_value=response) as send:
        client.stock_candlesticks(as_dataframe=False)
        client.index_minutes(as_dataframe=False)
        client.kline_pattern_annotations(raw=True)
        client.stock_realtime_minute_kline(as_dataframe=False)
        with metrics.connection_probe():
            client.stock_realtime_minute_kline(as_dataframe=False)
        response._content = b'{"code":200,"data":{"records":[]}}'
        client.kline_pattern_annotations(raw=True)
        response.status_code = 429
        with pytest.raises(Exception):
            client.semantic_search_news(query="private", raw=True)
        assert send.call_count == 7
    row, = metrics.snapshot()["rows"]
    assert row["host"] == "ftai-desktop"
    assert row["counts"] == dict(sdk_data=4, sdk_empty=1, sdk_limited=1,
                                 access_free=1, access_basic=1, access_advanced=1, access_pro=1)
    assert "private" not in (local / "ftai-desktop.json").read_text()
    assert not metrics.record_ui(["access_pro"])["ok"]


@pytest.mark.parametrize("code,event", [("auth_required", "sdk_auth"), ("capability_limited", "sdk_restricted"),
                                        ("upstream_unavailable", "sdk_network"), ("other", "sdk_failed")])
def test_sdk_failure_does_not_grant_access(local, code, event):
    def fail(path):
        raise ValueError("private")

    with pytest.raises(ValueError, match="private"):
        metrics.observe_sdk(fail, lambda exc: (code, ""))("api/v3/market/data/kline-pattern-annotations")
    assert metrics.snapshot()["rows"][0]["counts"] == {event: 1}


def test_sdk_unknown_and_empty_do_not_imply_tiers(local):
    get = metrics.observe_sdk(lambda path, **kw: kw["raw_data"], None)
    path = "api/v4/market/data/stock-realtime-minute-kline"
    for payload in [{"code": 403}, {"code": 200, "data": {}}, {"code": 200, "data": []}]:
        assert get(path, raw=True, raw_data=payload) is payload
    get("api/v5/market/data/stock-realtime-minute-kline", raw_data=[{"value": 1}])
    assert metrics.snapshot()["rows"][0]["counts"] == {"sdk_unknown": 2, "sdk_empty": 1, "sdk_data": 1}


@pytest.fixture
def shared(local, monkeypatch):
    from core import usage_upload as upload
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("SUPERKLINE_METRICS")
    monkeypatch.setattr(upload, "ENDPOINT", "https://example.invalid/v1/counts")
    monkeypatch.setattr(upload, "schedule", lambda *a: None)
    return upload


def test_share_only_new_events_then_opt_out(shared, local, monkeypatch):
    sent = []
    monkeypatch.setattr(shared, "post", lambda key, body: sent.append((key, body)) or True)
    assert metrics.handle_ui({"mode": "local"})["metrics_mode"] == "local"
    metrics.record("draw")
    assert not (local / "dsh.outbox").exists()
    assert metrics.handle_ui({"mode": "share"})["ok"]
    metrics.record("chart")
    shared.flush(local, "dsh")
    shared.flush(local, "dsh")
    [(key, body)] = sent
    assert len(key) == 64
    assert body == {"schema": 2, "host": "dsh", "day": metrics._today().isoformat(),
                    "revision": 1, "counts": {"chart": 1}, "d1": 0, "d7": 0}
    metrics.record("draw")
    assert metrics.handle_ui({"mode": "off"})["ok"]
    metrics.record("draw")
    shared.flush(local, "dsh")
    assert len(sent) == 1 and not (local / "dsh.outbox").exists()
    assert metrics.snapshot()["rows"][0]["counts"]["draw"] == 2
    assert not metrics.handle_ui({"mode": "share", "events": ["chart"]})["ok"]


def test_share_rotates_each_day_and_host(shared, local, monkeypatch):
    reports = []
    monkeypatch.setattr(shared, "post", lambda key, body: reports.append((key, body)) or True)
    for offset in (0, 1, 7):
        monkeypatch.setattr(metrics, "_today", lambda: date(2026, 12, 10) + timedelta(days=offset))
        metrics.record("chart_visible")
        shared.flush(local, "dsh")
    monkeypatch.setenv("FT_KLINE_HOST", "ftai-desktop")
    metrics.record("chart_visible")
    shared.flush(local, "ftai-desktop")
    assert len({k for k, _ in reports}) == 4
    assert [(r["d1"], r["d7"]) for _, r in reports] == [(0, 0), (1, 0), (0, 1), (0, 0)]


def test_share_network_failure_never_breaks_the_chart(shared, local, monkeypatch):
    def fail(*args):
        raise OSError()
    monkeypatch.setattr(shared, "post", fail)
    metrics.record("chart_visible")
    shared.flush(local, "dsh")
    assert metrics.snapshot()["rows"][0]["active"] == 1
    assert metrics._read(local / "dsh.outbox")["retries"] == 1
    monkeypatch.setenv("SUPERKLINE_METRICS", "off")
    assert not metrics.handle_ui({"mode": "share"})["ok"]
    assert not metrics.enabled()


def test_transport_routes_without_netrc_or_redirects(shared, monkeypatch):
    import requests
    from unittest.mock import patch

    proxy = {"https": "http://proxy.invalid"}
    monkeypatch.setattr(requests.utils, "get_environ_proxies", lambda url: proxy)
    with patch("requests.sessions.get_netrc_auth", side_effect=AssertionError), \
            patch("requests.Session.send") as send:
        send.return_value.status_code = 302
        assert not shared.post("a" * 64, {"schema": 2})
        request = send.call_args.args[0]
        assert request.url == shared.ENDPOINT
        assert not {"authorization", "cookie"} & {k.lower() for k in request.headers}
        assert send.call_args.kwargs["allow_redirects"] is False
        assert send.call_args.kwargs["proxies"]["https"] == proxy["https"]


@pytest.mark.parametrize("routes,expected", [
    ({"no": "localhost,127.0.0.1"}, {"https": "http://system.invalid"}),
    ({}, {}),
    ({"https": "http://explicit.invalid"}, {"https": "http://explicit.invalid"}),
])
def test_macos_proxy_with_host_bypass_list(shared, monkeypatch, routes, expected):
    import sys
    import requests
    from types import SimpleNamespace
    from unittest.mock import patch

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setitem(sys.modules, "_scproxy", SimpleNamespace(
        _get_proxies=lambda: {"https": "http://system.invalid"}))
    monkeypatch.setattr(requests.utils, "get_environ_proxies", lambda url: routes)
    with patch("requests.Session.send") as send:
        shared.post("a" * 64, {"schema": 2})
        assert dict(send.call_args.kwargs["proxies"]) == expected


def test_no_automatic_upload_in_ci(shared, monkeypatch):
    monkeypatch.setenv("CI", "1")
    assert not metrics.enabled()
    assert not metrics.sharing_available()

"""Exercise the installed SDK's requests without credentials or live traffic."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import ftshare
import pytest

from tools.fetch import FTSHARE_GATEWAY_BASE_URL, _ftshare_market_api


@pytest.mark.parametrize("configured,expected", [
    ("https://market.ft.tech/gateway/", FTSHARE_GATEWAY_BASE_URL),
    (FTSHARE_GATEWAY_BASE_URL, FTSHARE_GATEWAY_BASE_URL),
    ("https://custom.example.invalid/financial/", "https://custom.example.invalid/financial/"),
])
def test_client_migrates_official_gateway_without_mutating_sdk_or_custom_config(configured, expected):
    with patch("ftshare.BASE_URL", configured), patch.dict(os.environ, {"FTSHARE_API_KEY": "test-gateway-key"}), \
            patch("tools.fetch._refresh_persisted_ftshare_key"):
        client = _ftshare_market_api(timeout=3)
        assert client.base_url == expected
        assert ftshare.get_base_url() == configured
        response = SimpleNamespace(status_code=200, json=lambda: {"code": 200, "data": []})
        with patch.object(client.session, "get", return_value=response) as request:
            client.get("api/v1/market/data/stock-candlesticks", raw=True, symbol="TEST.X")
        assert request.call_count == 1
        assert request.call_args.args == (expected + "api/v1/market/data/stock-candlesticks",)
        assert request.call_args.kwargs["params"] == {"symbol": "TEST.X"}
        assert request.call_args.kwargs["headers"]["FTSHARE_API_KEY"] == "test-gateway-key"
        assert request.call_args.kwargs["timeout"] == 3


def test_anonymous_client_uses_new_gateway_without_an_empty_api_key_header():
    with patch("ftshare.BASE_URL", "https://market.ft.tech/gateway/"), \
            patch.dict(os.environ, {"FTSHARE_API_KEY": ""}), patch("tools.fetch._refresh_persisted_ftshare_key"):
        client = _ftshare_market_api(timeout=3)
        assert client.base_url == FTSHARE_GATEWAY_BASE_URL
        assert "FTSHARE_API_KEY" not in client.headers


@pytest.mark.parametrize("host", ["dsh", "codex", "workbuddy", "ftai-desktop"])
@pytest.mark.parametrize("credential", ["anonymous", "key", "oauth"])
def test_prepared_gateway_requests_are_tagged_only_for_registered_hosts(monkeypatch, host, credential):
    from urllib.parse import parse_qs, urlsplit
    from requests import Response

    monkeypatch.delenv("SUPERKLINE_GATEWAY_UTM", raising=False)
    monkeypatch.setenv("FT_KLINE_HOST", host)
    monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "1" if host in ("codex", "workbuddy") else "0")
    monkeypatch.setenv("FTSHARE_API_KEY", "test-gateway-key" if credential == "key" else "")
    monkeypatch.setattr(ftshare, "BASE_URL", "https://market.ft.tech/gateway/")
    with patch("tools.fetch._refresh_persisted_ftshare_key"), \
            patch("tools.fetch.ftai_oauth.signed_in", return_value=credential == "oauth"), \
            patch("tools.fetch.ftai_oauth.access_token", return_value="test-oauth"):
        client = _ftshare_market_api(timeout=3)
    expected = {} if host == "ftai-desktop" else {
        "utm_source": ["dsh_kline"], "utm_medium": ["AI"], "utm_campaign": [host]}
    if host == "dsh":
        expected["utm_campaign_id"] = ["dsh_kline-chennel"]
    response = Response()
    response.status_code = 200
    response._content = b'{"code":200,"data":[]}'
    with patch.object(client.session, "send", return_value=response) as send:
        client.get("api/v1/market/data/index-candlesticks", raw=True, limit=2)
        client.session.get(client.base_url + "api/v3/market/data/kline-pattern-annotations/test",
                           headers=client.headers, stream=True, allow_redirects=False)
    assert send.call_count == 2
    for i, call in enumerate(send.call_args_list):
        request = call.args[0]
        url = urlsplit(request.url)
        assert url.hostname == "ftai.chat" and url.path.startswith("/ftshare-gateway/api/")
        assert parse_qs(url.query) == (expected if i else dict(expected, limit=["2"]))
        assert request.headers.get("FTSHARE_API_KEY") == ("test-gateway-key" if credential == "key" else None)
        assert request.headers.get("Authorization") == ("Bearer test-oauth" if credential == "oauth" else None)


def test_gateway_attribution_can_be_disabled_and_preserves_custom_clients(monkeypatch):
    from tools.fetch import _with_gateway_attribution
    market = SimpleNamespace(session=SimpleNamespace(params={}))
    monkeypatch.setenv("SUPERKLINE_GATEWAY_UTM", "0")
    _with_gateway_attribution(market, FTSHARE_GATEWAY_BASE_URL)
    assert not market.session.params
    monkeypatch.setenv("SUPERKLINE_GATEWAY_UTM", "1")
    for endpoint in ("https://custom.example.invalid/", "https://ftai.chat/other/",
                     "https://ftai.chat.evil.invalid/ftshare-gateway/", "http://ftai.chat/ftshare-gateway/"):
        _with_gateway_attribution(market, endpoint)
        assert not market.session.params
    market.session.params = {"utm_source": "owned"}
    _with_gateway_attribution(market, FTSHARE_GATEWAY_BASE_URL)
    assert market.session.params == {"utm_source": "owned"}


def test_generated_sdk_endpoints_default_to_channel_tags(monkeypatch):
    """Exercise the SDK's generated methods, with no live calls or credentials."""
    from urllib.parse import parse_qs, urlsplit
    from requests import Response

    for name in ("FT_KLINE_HOST", "FT_KLINE_CODEX_MEMORY_ONLY", "FTSHARE_API_KEY", "SUPERKLINE_GATEWAY_UTM"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(ftshare, "BASE_URL", FTSHARE_GATEWAY_BASE_URL)
    with patch("tools.fetch._refresh_persisted_ftshare_key"), patch("tools.fetch.ftai_oauth.signed_in", return_value=False):
        client = _ftshare_market_api(timeout=3)
    response = Response()
    response.status_code = 200
    response._content = b'{"code":200,"data":[]}'
    endpoints = [
        "stock_candlesticks", "index_candlesticks", "stock_minutes", "index_minutes",
        "etf_candlesticks", "etf_minutes", "global_index_daily_kline", "hk_candlesticks",
        "eastmoney_us_stock_daily_ohlc", "kline_pattern_annotations", "semantic_search_news",
        "eastmoney_rank", "company_list", "eastmoney_sector_flow",
    ]
    with patch.object(client.session, "send", return_value=response) as send:
        for method in endpoints:
            getattr(client, method)(raw=True)
    assert send.call_count == len(endpoints)
    for call in send.call_args_list:
        url = urlsplit(call.args[0].url)
        tags = {k: v for k, v in parse_qs(url.query).items() if k.startswith("utm_")}
        assert tags == {"utm_source": ["dsh_kline"], "utm_campaign": ["dsh"],
                        "utm_medium": ["AI"], "utm_campaign_id": ["dsh_kline-chennel"]}


@pytest.mark.parametrize("host", ["dsh", "codex", "workbuddy"])
def test_default_utm_across_installed_sdk_registry(monkeypatch, host):
    import re
    from urllib.parse import parse_qs, urlsplit

    from ftshare.base import ENDPOINTS
    from requests import Response

    monkeypatch.delenv("SUPERKLINE_GATEWAY_UTM", raising=False)
    monkeypatch.setenv("FT_KLINE_HOST", host)
    monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "1" if host == "codex" else "0")
    monkeypatch.setenv("FTSHARE_API_KEY", "")
    monkeypatch.setattr(ftshare, "BASE_URL", FTSHARE_GATEWAY_BASE_URL)
    with patch("tools.fetch._refresh_persisted_ftshare_key"), patch("tools.fetch.ftai_oauth.signed_in", return_value=False):
        client = _ftshare_market_api(timeout=3)
    response = Response()
    response.status_code = 200
    response._content = b'{"code":200,"data":[]}'
    with patch.object(client.session, "send", return_value=response) as send:
        for method, endpoint in ENDPOINTS.items():
            path_params = {k: "sample" for k in re.findall(r"{([^}]+)}", endpoint.path)}
            client._call_endpoint(method, path_params=path_params, raw=True)
    assert send.call_count == len(ENDPOINTS) > 0
    for call in send.call_args_list:
        request = call.args[0]
        assert request.url.startswith(FTSHARE_GATEWAY_BASE_URL)
        tags = parse_qs(urlsplit(request.url).query)
        assert tags["utm_campaign"] == [host]
        assert tags["utm_source"] == ["dsh_kline"]
        assert tags["utm_medium"] == ["AI"]
        assert tags.get("utm_campaign_id") == (["dsh_kline-chennel"] if host == "dsh" else None)

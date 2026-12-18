from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from core.referral import ftshare_referral_url
from tools.fetch import FT_CONTRACTS, ftshare_contract_status


def test_referral_labels_preserve_queries_and_leave_api_requests_unchanged():
    for campaign in ["dsh", "codex", "workbuddy"]:
        url = urlsplit(ftshare_referral_url("https://ftai.chat/?keep=1&utm_source=old&utm_source=other&utm_content=old#plans", campaign=campaign))
        query = parse_qs(url.query)
        assert query["utm_source"] == ["dsh_kline"]
        assert query["utm_medium"] == ["AI"]
        assert query["utm_campaign"] == [campaign]
        assert set(query) == {"utm_source", "utm_medium", "utm_campaign", "keep"}
        assert query["keep"] == ["1"] and url.fragment == "plans"
    for raw in ["https://market.ft.tech/gateway/api/v4/market/data/stock-realtime-minute-kline", "https://market.ft.tech/gateway/", "https://ftai.chat/ftshare-gateway/mcp", "https://ftai.chat/ftshare-gateway/api/v1/market/data/stock-candlesticks", "https://ftai.chat.evil.test/ftshare", "https://ftai.chat@evil.test/", "https://gu.qq.com/"]:
        assert ftshare_referral_url(raw) == raw


def test_new_and_retired_human_links_share_current_destinations():
    for original, target in [
        ("https://ftai.chat/", "https://ftai.chat/"),
        ("https://ftai.chat/ftshare/", "https://ftai.chat/"),
        ("https://ftai.chat/api-keys", "https://ftai.chat/api-keys"),
        ("https://ftai.chat/me/profile", "https://ftai.chat/api-keys"),
        ("https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3", "https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3"),
        ("https://market.ft.tech/gateway/doc/p/pb8eizu3", "https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3"),
    ]:
        result = urlsplit(ftshare_referral_url(original + "?keep=1#section"))
        assert result.scheme + "://" + result.netloc + result.path == target
        assert parse_qs(result.query)["utm_source"] == ["dsh_kline"]
        assert parse_qs(result.query)["keep"] == ["1"] and result.fragment == "section"


def test_host_diagnostics_tag_only_documentation_without_rewriting_contracts():
    original = {name: spec["doc"] for name, spec in FT_CONTRACTS.items()}
    for flag, campaign in [("0", "dsh"), ("1", "codex"), ("1", "workbuddy")]:
        with patch.dict("os.environ", {"FT_KLINE_CODEX_MEMORY_ONLY": flag, "FT_KLINE_HOST": campaign}):
            status = ftshare_contract_status()
        for name, spec in status.items():
            if "/ftshare-gateway/doc/" in original[name]:
                query = parse_qs(urlsplit(spec["doc"]).query)
                assert query["utm_source"] == ["dsh_kline"]
                assert query["utm_campaign"] == [campaign]
            else:
                assert spec["doc"] == original[name]
    assert original == {name: spec["doc"] for name, spec in FT_CONTRACTS.items()}

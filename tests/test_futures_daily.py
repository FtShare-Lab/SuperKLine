from types import SimpleNamespace

from tools import fetch


class PagedMarket:
    def __init__(self):
        self.pages = []
        self.session = SimpleNamespace(params={"utm_campaign_id": "legacy", "utm_source": "source"})

    def get(self, path, **params):
        assert path.endswith("/futures/daily-kline")
        self.pages.append(params["page"])
        assert params["end_date"] == "20240531"
        assert params["symbol"] == "A2405.DCE"
        item = {"symbol": "a2405", "trade_date": 20240510 + params["page"], "open": 90,
                "high": 92, "low": 88, "close": 91, "volume": 30, "open_interest": 500}
        return {"data": {"items": [item], "total": 501}}


def test_expired_contract_paginates_and_keeps_open_interest():
    market = PagedMarket()
    rows = fetch._normalize_raw(fetch._fetch_futures_daily(market, "A2405.DCE", 600))
    assert market.pages == [1, 2]
    assert market.session.params == {"utm_source": "source"}
    assert len(rows) == 2 and rows[-1]["open_interest"] == 500
    assert rows[-1]["time"] - rows[0]["time"] == 86400


def test_futures_use_distinct_identity_and_unsupported_periods_stop_before_stock_routes():
    from core.symbol_identity import explicit_identity_error
    assert explicit_identity_error("IF9999.CFFEX", "IF9999.CFFEX") is None
    assert explicit_identity_error("AAPL.DCE", "AAPL.DCE")
    assert fetch._fetch_candles_ftshare("IF9999.CFFEX", interval="minute")["error"] == "unsupported_interval"
    assert fetch._fetch_candles_ftshare("IF9999.CFFEX", adjust="forward")["error"] == "unsupported_adjustment"
    assert fetch.search_symbols("豆一主连")["results"][0]["symbol"] == "A9999.DCE"
    assert fetch.fetch_security_workspace("IF9999.CFFEX")["security_workspace"]["instrument_type"] == "futures"

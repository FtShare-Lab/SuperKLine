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
    assert fetch._fetch_candles_ftshare("IF9999.CFFEX", interval="minute", interval_value=19)["error"] == "unsupported_interval"
    assert fetch._fetch_candles_ftshare("IF9999.CFFEX", adjust="forward")["error"] == "unsupported_adjustment"
    assert fetch.search_symbols("豆一主连")["results"][0]["symbol"] == "A9999.DCE"
    assert fetch.fetch_security_workspace("IF9999.CFFEX")["security_workspace"]["instrument_type"] == "futures"


def test_native_minutes_keep_exchange_trading_date_and_partial_bucket():
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Asia/Shanghai")
    ms = int(datetime(2026, 12, 28, 21, tzinfo=zone).timestamp()) * 1000
    base = {"symbol": "a2705", "exchange": "DCE", "trade_date": 20261229, "volume": 13,
            "open": 91, "high": 92, "low": 89, "close": 90, "open_interest": 123}

    def get(path, **params):
        assert path.endswith("/futures_minutes/single") and params["symbol"] == "A2705"
        step = params["interval"]
        marks = [0, 1, 2, 15, 16] if step == "1min" else [2, 16]
        items = [{**base, "datetime": ms + n * 60000, "bar_interval": step} for n in marks]
        return {"data": {"items": items, "total": len(items)}}

    market = SimpleNamespace(get=get)
    rows = fetch._normalize_raw(fetch._fetch_futures_minutes(market, "A2705.DCE", 15, 1, "2026-12-29"))
    assert [(r["open_time"], r["time"]) for r in rows] == [
        (ms // 1000, ms // 1000 + 180), (ms // 1000 + 900, ms // 1000 + 1020)]
    assert all(r["trading_date"] == "2026-12-29" and r["open_interest"] == 123 for r in rows)
    import pytest
    with pytest.raises(ValueError, match="contract mismatch"):
        fetch._fetch_futures_minutes(market, "A2705.SHFE", 15, 1, "2026-12-29")


def test_listed_fund_routes_and_sec_statement_fields():
    for code in ("161725.XSHE", "501018.XSHG", "506099.XSHG"):
        assert fetch._is_lof_symbol(code) and not fetch._is_etf_symbol(code)
    for code in ("159915.XSHE", "510300.XSHG"):
        assert fetch._is_etf_symbol(code) and not fetch._is_lof_symbol(code)

    def get(path, **params):
        assert path == "fzt/data/us-financials/income-statement"
        assert params["stock_code"] == "AAPL.US" and params["report_type"] == "FY"
        return {"data": {"records": [{"stock_code": "AAPL.US", "period_end": 20260926,
                                      "report_currency": "USD", "operating_revenue": "100", "consolidated_net_income": "0"}]}}

    report = fetch._workspace_financials(fetch._sec_income_rows(SimpleNamespace(get=get), stock_code="AAPL.US"))
    assert report["unit"] == "USD" and report["rows"][0][0] == "20260926"
    assert report["rows"][0][2] != "--"


def test_night_session_cutoff_depends_on_window_kind():
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Asia/Shanghai")
    def bar(hour, minute, trade_date):
        stamp = datetime(2024, 4, 12, hour, minute, tzinfo=zone)
        return {"datetime": int(stamp.timestamp()) * 1000, "trade_date": trade_date,
                "bar_interval": "1min", "symbol": "au2406", "exchange": "SHFE"}

    items = [bar(14, 59, 20240412), bar(21, 0, 20240415)]
    market = SimpleNamespace(get=lambda *a, **k: {"data": {"total": 2, "items": items}})
    args = (market, "AU2406.SHFE", 1, 1, "2024-04-12")
    assert [r["trading_date"] for r in fetch._fetch_futures_minutes(*args)] == ["2024-04-12"]
    assert [r["trading_date"] for r in fetch._fetch_futures_minutes(*args, calendar_window=True)] == ["2024-04-15"]


def test_futures_window_metadata_uses_last_visible_bar(monkeypatch):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Asia/Shanghai")
    def bar(hour, minute, day):
        start = int(datetime(2024, 4, 12, hour, minute, tzinfo=zone).timestamp())
        return {"open_time": start, "time": start + 60, "trading_date": day}

    rows = [bar(14, 58, "2024-04-12"), bar(14, 59, "2024-04-12"), bar(21, 0, "2024-04-15")]
    monkeypatch.setattr(fetch, "fetch_candles", lambda *a, **k: {
        "ok": True, "instrument_type": "futures", "rows": rows, "available_sessions": 2,
        "as_of": rows[-1]["time"], "trading_date": "2024-04-15", "data_freshness": {"status": "stale"}})
    r = fetch.fetch_chart_window("AU2406.SHFE", "minute", 1, "none", {
        "start_date": "2024-04-12", "end_date": "2024-04-12", "start_time": "14:58", "end_time": "15:00"})
    assert r["count"] == 2 and r["available_sessions"] == 1
    assert r["trading_date"] == r["data_freshness"]["trading_date"] == "2024-04-12"
    assert r["as_of"] == r["data_freshness"]["as_of"] == rows[1]["time"]

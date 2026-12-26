from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from tools.fetch import _mainland_minute_bars


ZONE = ZoneInfo("Asia/Shanghai")


def stamp(day, hour, minute):
    return int(datetime(2026, 12, day, hour, minute, tzinfo=ZONE).timestamp())


def bars(start, step=5, count=24):
    return [
        {"open_time": start + i * step * 60, "time": start + (i + 1) * step * 60,
         "open": i + 10, "high": i + 13, "low": i + 9, "close": i + 11, "volume": i + 1}
        for i in range(count)
    ]


@pytest.mark.parametrize(("step", "per_half"), [(15, 8), (19, 6), (20, 6), (40, 3)])
def test_verified_intervals_restart_at_each_session_and_match_ohlcv(step, per_half):
    source_step = 15 if step == 15 else 1 if step == 19 else 5
    starts = [stamp(day, h, m) for day in (17, 18) for h, m in ((9, 30), (13, 0))]
    rows = [row for start in starts for row in bars(start, source_step, 120 // source_step)]
    result = _mainland_minute_bars(rows, source_step=source_step, step=step, closed_at=stamp(18, 15, 0))
    assert len(result) == len(starts) * per_half
    for index, start in enumerate(starts):
        actual = result[index * per_half:(index + 1) * per_half]
        assert [row["open_time"] for row in actual] == [start + i * step * 60 for i in range(per_half)]
        assert all(row["time"] - row["open_time"] == step * 60 for row in actual)
        for bar, row in enumerate(actual):
            first, last = bar * (step // source_step), (bar + 1) * (step // source_step) - 1
            assert (row["open"], row["high"], row["low"], row["close"], row["volume"]) == (
                first + 10, last + 13, first + 9, last + 11, sum(range(first + 1, last + 2))
            )


def test_missing_mislabelled_partial_and_future_rows_cannot_make_complete_bars():
    start = stamp(18, 9, 30)
    rows = bars(start)
    del rows[2]["open_time"]
    rows[8]["open_time"] += 60
    rows[16]["time"] -= 60
    result = _mainland_minute_bars(rows, source_step=5, step=20, closed_at=stamp(18, 11, 28))
    assert [(row["open_time"], row["time"]) for row in result] == [
        (stamp(18, 9, 50), stamp(18, 10, 10)), (stamp(18, 10, 30), stamp(18, 10, 50)),
    ]


def test_historical_end_pins_the_provider_and_candle_cache(monkeypatch):
    from tools import fetch

    requested = []
    events = []
    monkeypatch.setattr(fetch, "record_usage", events.append)
    source = {day: bars(stamp(day, 9, 30), 15, 8) + bars(stamp(day, 13, 0), 15, 8) for day in (17, 18, 22)}

    def history(_market, *, until_ts_millis, since_ts_millis, **_kwargs):
        requested.append(until_ts_millis)
        # Simulate an inclusive endpoint also returning a newer stray candle.
        return [row for rows in source.values() for row in rows if
                since_ts_millis <= row["time"] * 1000 <= until_ts_millis] + source[22][-1:]

    monkeypatch.setattr(fetch, "ftshare_available", lambda: True)
    monkeypatch.setattr(fetch, "_ftshare_market_api", lambda **_kwargs: object())
    monkeypatch.setattr(fetch, "_symbol_name", lambda _, symbol: symbol)
    monkeypatch.setattr(fetch, "_ftshare_stock_minutes", history)
    monkeypatch.setattr(fetch, "_latest_session_close_millis", lambda _: stamp(22, 15, 0) * 1000)
    monkeypatch.setattr(fetch, "_refresh_persisted_ftshare_key", lambda: None)
    monkeypatch.setattr(fetch, "_ftshare_credential_source", lambda: "none")
    monkeypatch.setattr(fetch, "_candle_cache", {})
    options = dict(interval="minute", interval_value=15, session_count=1)
    for day in (18, 17, 18):
        result = fetch.fetch_candles("300097.XSHE", history_end_date=f"2026-12-{day}", **options)
        assert result["ok"]
        assert result["history_end_date"] == f"2026-12-{day}"
        assert [row["time"] for row in result["rows"]] == [row["time"] for row in source[day]]
    latest = fetch.fetch_candles("300097.XSHE", **options)
    assert latest["ok"] and latest["rows"][-1]["time"] == stamp(22, 15, 0)
    # Pinned history and the latest 15m chart use history permission.
    # A cache hit must not count as another provider request.
    assert events == ["history", "history", "cache_fresh", "history"]
    assert events.count("history") == len(requested) == 3
    assert requested == [stamp(day, 15, 0) * 1000 for day in (18, 17, 22)]
    assert fetch.fetch_candles("300097.XSHE", history_end_date="2026-02-30", **options)["error"] == "invalid_history_end_date"


def test_explicit_minute_window_pages_back_until_its_start(monkeypatch):
    from tools import fetch

    cutoffs = []

    def provider(symbol, *, history_end_date, **options):
        cutoffs.append(history_end_date)
        days = (17, 18) if history_end_date.endswith("18") else (15, 16)
        rows = [row for day in days for row in bars(stamp(day, 9, 30), 15, 8)]
        return dict(ok=True, symbol=symbol, rows=rows, history_end_date=history_end_date,
                    exchange_timezone="Asia/Shanghai", interval="minute", interval_value=15)

    monkeypatch.setattr(fetch, "_fetch_candles_provider", provider)
    monkeypatch.setattr(fetch, "_refresh_persisted_ftshare_key", lambda: None)
    args = dict(interval="minute", interval_value=15, history_start_date="2026-12-15",
                history_end_date="2026-12-18")
    result = fetch.fetch_candles("002446.XSHE", **args)
    assert cutoffs == ["2026-12-18", "2026-12-16"]
    assert result["count"] == 32 and result["available_sessions"] == 4
    assert result["rows"][0]["open_time"] == stamp(15, 9, 30)
    assert result["history_end_date"] == "2026-12-18"
    assert fetch.fetch_candles("002446.XSHE", limit=16, **args)["error"] == "custom_window_unavailable"
    assert fetch.fetch_candles("002446.XSHE", limit=31, **args)["error"] == "custom_window_unavailable"

import asyncio
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import server
from tools.ftshare_double_top import FtShareDoubleTop


def sample_replay():
    first = datetime(2026, 1, 6, 9, 30, tzinfo=ZoneInfo("Asia/Shanghai"))
    opens = [first + timedelta(minutes=15 * i) for i in range(8)]
    opens.extend(first.replace(hour=13, minute=0) + timedelta(minutes=15 * i) for i in range(3))
    price_levels = [10.5, 11.1, 12.2, 11.4, 10.8, 11.4, 12.0, 11.1, 10.7, 10.4, 10.3]
    rows, points = [], []
    for opened, price in zip(opens, price_levels, strict=True):
        close = opened + timedelta(minutes=15)
        rows.append({"open_time": int(opened.timestamp()), "time": int(close.timestamp()),
                     "open": price - .1, "high": price, "low": price - .3,
                     "close": price - .2, "volume": 10})
        points.append({"time": opened.strftime("%Y-%m-%d %H:%M"), "price": price, "label": "形态触及"})
    record = dict(
        pattern="双重顶", stock_code="600001", time_basis="bar_open", start_time=points[0]["time"],
        end_time=points[-1]["time"], key_points=points, neckline_price=10.5,
    )
    return rows, record


def import_sample(rows, record, *, symbol="600001.XSHG"):
    with patch("server.publish_chart", return_value=("current-session", "")) as publish, patch("server.record_usage"):
        result = asyncio.run(server.analyze_kline_rows(
            rows, symbol, interval="minute", limit=2, ftshare_double_top=FtShareDoubleTop.model_validate(record),
        ))
        return result.structuredContent, publish


def test_double_top_import_opens_complete_window_and_keeps_all_points():
    rows, record = sample_replay()
    result, publish = import_sample(rows, record)
    assert result["chart_ready"] and result["interval_value"] == 15
    assert result["shape_import"]["status"] == "complete"
    payload = publish.call_args.args[0]
    assert result["count"] == 11
    assert payload["range_key"] == "custom"
    assert payload["display_window"] == {
        "start_date": "2026-01-06", "end_date": "2026-01-06",
        "start_time": "09:30", "end_time": "13:45",
    }
    points = [item for item in payload["chartCommands"] if item["type"] == "DRAW_AGENT_ANNOTATION"]
    assert [(p["time"], p["price"], p["text"]) for p in points] == [
        (bar["time"], anchor["price"], anchor["label"]) for bar, anchor in zip(rows, record["key_points"], strict=True)
    ]
    assert len({p["id"] for p in points}) == 11
    lines = [item for item in payload["chartCommands"] if item["type"] == "DRAW_HORIZONTAL_LINE"]
    assert [item["price"] for item in lines] == [10.5]
    _, again = import_sample(rows, record)
    assert again.call_args.args[0]["chartCommands"] == payload["chartCommands"]


def test_double_top_import_reports_outstanding_points_and_rejects_wrong_chart():
    rows, record = sample_replay()
    record["key_points"][2]["price"] = 123
    del rows[3]
    result, _ = import_sample(rows, record)
    replay = result["shape_import"]
    assert replay["status"] == "partial"
    assert [p["reason"] for p in replay["unresolved"]] == ["price_not_in_bar_ohlc", "missing_bar_open"]
    rejected, publish = import_sample(rows, record, symbol="600002.XSHG")
    assert not rejected["ok"]
    publish.assert_not_called()


def test_double_top_import_rejects_rows_without_confirmed_open_times():
    rows, record = sample_replay()
    rows[0].pop("open_time")
    rejected, publish = import_sample(rows, record)
    assert not rejected["ok"]
    publish.assert_not_called()

import asyncio
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import server
from tools.ftshare_pattern_replay import FtShareDoubleTop, FtSharePattern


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


def import_sample(rows, record, *, symbol="600001.XSHG", legacy=True, indicators=None):
    args = ({"ftshare_double_top": FtShareDoubleTop.model_validate(record)} if legacy
            else {"ftshare_pattern": FtSharePattern.model_validate(record)})
    with patch("server.publish_chart", return_value=("current-session", "")) as publish, patch("server.record_usage"):
        result = asyncio.run(server.analyze_kline_rows(
            rows, symbol, interval="minute", limit=2, indicators=indicators, **args,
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
    assert [p["reason"] for p in replay["unresolved"]] == ["missing_bar_open"]
    assert replay["warnings"] == [{"index": 2, "reason": "price_not_in_bar_ohlc"}]
    rejected, publish = import_sample(rows, record, symbol="600002.XSHG")
    assert not rejected["ok"]
    publish.assert_not_called()


def test_replay_preserves_supplied_prices_even_when_none_match_ohlc():
    rows, record = sample_replay()
    record.update(pattern="上升旗形", key_points=[
        {"time": "2026-01-06 09:30", "price": 10.25, "label": "下轨"},
        {"time": "2026-01-06 09:45", "price": 11.25, "label": "上轨"},
    ])
    result, publish = import_sample(rows, record, legacy=False)
    replay = result["shape_import"]
    assert replay["status"] == "complete" and not replay["unresolved"]
    assert [w["index"] for w in replay["warnings"]] == [0, 1]
    commands = publish.call_args.args[0]["chartCommands"]
    assert [(c["time"], c["price"], c["text"]) for c in commands if c["type"] == "DRAW_AGENT_ANNOTATION"] == [
        (rows[0]["time"], 10.25, "下轨"), (rows[1]["time"], 11.25, "上轨"),
    ]


def test_replay_uses_model_boundaries_as_an_inclusive_display_range():
    rows, record = sample_replay()
    record.update(pattern="下降三角形", start_time="2026-01-06 09:49", end_time="2026-01-06 10:30",
                  key_points=record["key_points"][2:4])
    result, publish = import_sample(rows, record, legacy=False)
    replay = result["shape_import"]
    assert replay["status"] == "complete" and result["count"] == 4
    assert replay["shape_start"] == "2026-01-06 09:49"
    assert replay["shape_end"] == "2026-01-06 10:30"
    assert replay["display_window"] == {
        "start_date": "2026-01-06", "end_date": "2026-01-06",
        "start_time": "09:45", "end_time": "10:45",
    }
    points = [c for c in publish.call_args.args[0]["chartCommands"] if c["type"] == "DRAW_AGENT_ANNOTATION"]
    assert [p["time"] for p in points] == [row["time"] for row in rows[2:4]]


def test_same_bar_shape_gets_adjacent_chart_context():
    rows, record = sample_replay()
    point = record["key_points"][2]
    record.update(pattern="突破缺口", start_time=point["time"], end_time=point["time"],
                  key_points=[point, {**point, "label": "收盘", "price": rows[2]["close"]}])
    result, _ = import_sample(rows, record, legacy=False)
    replay = result["shape_import"]
    assert replay["status"] == "complete" and result["count"] == 2
    assert replay["display_window"]["start_time"] == "09:45"
    assert replay["display_window"]["end_time"] == "10:15"
    assert [p["bar_close"] for p in replay["anchors"]] == [rows[2]["time"]] * 2


def test_double_top_import_rejects_rows_without_confirmed_open_times():
    rows, record = sample_replay()
    rows[0].pop("open_time")
    rejected, publish = import_sample(rows, record)
    assert not rejected["ok"]
    publish.assert_not_called()


def test_descending_triangle_keeps_repeated_labels_and_distinct_ids():
    rows, record = sample_replay()
    record.update(pattern="下降三角形", horizontal_levels=[{"label": "下沿", "price": 10.4}])
    result, publish = import_sample(rows, record, legacy=False)
    assert result["shape_import"]["pattern"] == "下降三角形"
    assert result["shape_import"]["status"] == "complete"
    commands = publish.call_args.args[0]["chartCommands"]
    annotations = [c for c in commands if c["type"] == "DRAW_AGENT_ANNOTATION"]
    assert len({(p["id"], p["time"]) for p in annotations}) == len({p["id"] for p in annotations}) == 11
    assert {p["text"] for p in annotations} == {"形态触及"}
    assert [c["price"] for c in commands if c["type"] == "DRAW_HORIZONTAL_LINE"] == [10.4]
    _, again = import_sample(rows, record, legacy=False)
    assert again.call_args.args[0]["chartCommands"] == commands


def test_breakout_gap_loads_previous_session_and_preserves_same_bar_prices():
    rows, record = sample_replay()
    previous = int(datetime(2026, 1, 5, 14, 45, tzinfo=ZoneInfo("Asia/Shanghai")).timestamp())
    rows.insert(0, dict(open_time=previous, time=previous + 900, open=12, high=12.4, low=11.8, close=12.2, volume=15))
    gap_open = record["start_time"]
    record.update(pattern="突破缺口", key_points=[
        {"time": "2026-01-05 14:45", "price": 11.8, "label": "缺口上沿"},
        {"time": "2026-01-05 14:45", "price": 12.2, "label": "前收盘"},
        *({"time": gap_open, "price": rows[1][field], "label": field} for field in ("high", "low", "close")),
    ])
    result, publish = import_sample(rows, record, legacy=False)
    replay = result["shape_import"]
    assert replay["status"] == "complete"
    assert replay["shape_start"] == "2026-01-06 09:30"
    assert replay["display_window"]["start_date"] == "2026-01-05"
    assert replay["display_window"]["start_time"] == "14:45"
    annotations = [c for c in publish.call_args.args[0]["chartCommands"] if c["type"] == "DRAW_AGENT_ANNOTATION"]
    assert len({p["id"] for p in annotations}) == 5
    assert [p["time"] for p in annotations] == [previous + 900] * 2 + [rows[1]["time"]] * 3
    assert [p["price"] for p in annotations] == [11.8, 12.2, *(rows[1][field] for field in ("high", "low", "close"))]
    partial, _ = import_sample(rows[1:], record, legacy=False)
    assert partial["shape_import"]["status"] == "partial"
    assert [p["reason"] for p in partial["shape_import"]["unresolved"]] == ["missing_bar_open"] * 2


def test_replay_uses_distinct_annotation_ids_for_patterns_sharing_one_window():
    rows, record = sample_replay()
    ids = set()
    for pattern in ("W底", "上升旗形", "箱体整理", "顶部岛形反转"):
        result, publish = import_sample(rows, {**record, "pattern": pattern}, legacy=False)
        assert result["shape_import"]["pattern"] == pattern
        commands = publish.call_args.args[0]["chartCommands"]
        points = [c for c in commands if c["type"] == "DRAW_AGENT_ANNOTATION"]
        assert len(points) == len(record["key_points"])
        assert not ids.intersection(p["id"] for p in points)
        ids.update(p["id"] for p in points)


def test_replay_rejects_both_input_forms_in_one_call():
    rows, record = sample_replay()
    with patch("server.publish_chart") as publish:
        result = asyncio.run(server.analyze_kline_rows(
            rows, "600001.XSHG", interval="minute",
            ftshare_double_top=FtShareDoubleTop.model_validate(record),
            ftshare_pattern=FtSharePattern.model_validate(record),
        ))
    assert result.structuredContent["error"] == "conflicting_pattern_inputs"
    publish.assert_not_called()


def test_context_retains_all_bars_and_highlights_only_inclusive_source_window():
    rows, record = sample_replay()
    record.update(pattern="下降三角形", include_context=True, start_time=record["key_points"][3]["time"],
                  end_time=record["key_points"][7]["time"], guides=[{"price": 10.4, "color": "green"}])
    record["key_points"] = record["key_points"][3:8]
    result, publish = import_sample(rows, record, legacy=False, indicators=[])
    assert not publish.call_args.args[0]["indicators"]
    assert not any(c["type"] == "SET_INDICATOR_SERIES" for c in publish.call_args.args[0]["chartCommands"])
    assert result["count"] == len(rows)
    highlight = {"first": rows[3]["time"], "last": rows[7]["time"]}
    assert result["shape_import"]["highlight"] == highlight
    points = [c for c in publish.call_args.args[0]["chartCommands"] if c["type"] == "DRAW_AGENT_ANNOTATION"]
    assert len(points) == len({p["id"] for p in points}) == 5
    assert all(p["ftshare_layer"] == {"name": record["pattern"], "highlight": highlight,
                                      "guides": record["guides"]} for p in points)


def test_codex_replay_matches_dsh_commands_and_reports_partial_without_guessing():
    import codex_server

    rows, record = sample_replay()
    record.update(pattern="突破缺口", include_context=True, start_time=record["key_points"][3]["time"],
                  guides=[{"price": 10.4, "color": "green"}])
    record["key_points"] = record["key_points"][2:7]
    del rows[4]
    expected, publisher = import_sample(rows, record, legacy=False, indicators=[])
    args = dict(rows=rows, symbol="600001.XSHG", interval="minute", limit=2, indicators=[],
                ftshare_pattern=FtSharePattern.model_validate(record))
    with patch.object(codex_server, "IS_CLI", False), patch.object(codex_server, "record_usage"):
        for compact in (True, False):
            result = asyncio.run(codex_server.analyze_kline_rows_tool(**args, compact=compact))
            data = result.structuredContent
            assert not result.isError and data["chart_ready"] and data["count"] == len(rows)
            assert data["shape_import"] == expected["shape_import"]
            assert data["shape_import"]["status"] == "partial"
            chart = data["chart_payload"] if compact else data
            assert chart["interval_value"] == data["interval_value"] == 15
            for key in ("display_window", "range_key", "chartCommands"):
                assert chart[key] == publisher.call_args.args[0][key]
        with patch.object(codex_server.STORE, "create") as store:
            for override in ({"adjust": "qfq"}, {"interval": "day"}, {"symbol": "000002.XSHE"}):
                invalid = asyncio.run(codex_server.analyze_kline_rows_tool(**{**args, **override}))
                assert invalid.isError and not invalid.structuredContent.get("chart_ready")
            store.assert_not_called()


def test_range_only_pattern_keeps_inclusive_bars_and_reports_why_no_points_were_drawn():
    rows, record = sample_replay()
    record.update(start_time=record["key_points"][2]["time"], end_time=record["key_points"][4]["time"])
    for supplied in (None, [], [{"label": "点", "price": 10.5, "time": "2026-01-05 09:30"}]):
        record["key_points"] = supplied
        result, publish = import_sample(rows, record, legacy=False, indicators=[])
        replay = result["shape_import"]
        assert result["chart_ready"] and result["count"] == 3
        assert replay["status"] == "partial" and replay["anchors"] == []
        commands = publish.call_args.args[0]["chartCommands"]
        assert not any(c["type"] == "DRAW_AGENT_ANNOTATION" for c in commands)
        layer = next(c["ftshare_layer"] for c in commands if c["type"] == "SET_FTSHARE_WINDOW")
        assert layer["highlight"] == {"first": rows[2]["time"], "last": rows[4]["time"]}
        assert layer["point_status"] == ("unmatched" if supplied else "not_provided")
        assert replay["unresolved"] if supplied else replay["warnings"] == [{"reason": "no_key_points"}]


def test_single_key_point_and_empty_window():
    rows, record = sample_replay()
    record["key_points"] = record["key_points"][:1]
    result, _ = import_sample(rows, record, legacy=False)
    assert len(result["shape_import"]["anchors"]) == 1
    record.update(start_time="2025-12-01 09:30", end_time="2025-12-02 15:00", include_context=True)
    del record["key_points"]
    rejected, publish = import_sample(rows, record, legacy=False)
    assert not rejected["ok"]
    publish.assert_not_called()


def test_source_price_guides_deduplicate_and_draw_only_explicit_bands():
    from tools.ftshare_pattern_replay import FtSharePattern, _source_levels
    shape = FtSharePattern(stock_code="000001", pattern="箱体整理", time_basis="bar_open",
        start_time="2026-12-18 09:30", end_time="2026-12-18 14:45", key_points=None,
        key_levels=[{"level": 11.7}, {"price": 11.8}, {"value": 11.75, "range": "11.74–11.76"},
                    {"price_range": "11.91 / 11.93"}, {"name": "箱体高度", "value": 0.2, "range": "约4.0%"}],
        support_levels=[11.7], resistance_levels=[11.8])
    guides, bands = _source_levels(shape)
    assert [g["price"] for g in guides] == [11.7, 11.8, 11.75, 11.74, 11.76, 11.91, 11.93]
    assert bands == [[11.74, 11.76]]

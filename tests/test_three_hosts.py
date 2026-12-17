"""Cross-host checks using isolated chart stores and the DSH function contract."""
import asyncio

import pytest

from codex_runtime.state import CodexChartStore
from codex_runtime.workbuddy_store import WorkBuddyStore
from codex_runtime.functions import run_chart_function, run_ta, list_chart_functions
from codex_runtime.drawing_tasks import draw_many
from tools.chart_functions import list_functions


def bars(nine=False):
    rows = []
    for i in range(220):
        p = (10 - max(0, i-210)/10) if nine else 20 + i*.03
        rows.append(dict(time=1700000000+i*86400, open=p, high=p+.03, low=p-.03, close=p, volume=1000))
    return rows


@pytest.fixture(params=["codex", "workbuddy"])
def store(request, tmp_path):
    return CodexChartStore() if request.param == "codex" else WorkBuddyStore(tmp_path)


def chart(store, nine=False):
    a = store.create(dict(symbol="601899.XSHG", interval="day",
                          chartCommands=[dict(type="SET_CANDLES", rows=bars(nine))]))
    return a.context_ref, 1, a.chart_session, "601899.XSHG"


def test_catalog():
    assert {f["name"] for f in list_functions()["functions"]} == {
        f["name"] for f in list_chart_functions()["functions"]}


@pytest.mark.parametrize("names", [("EMA",), ("SMA",), ("BBANDS",), ("EMA", "BBANDS")])
def test_ta(store, names):
    binding = chart(store)
    edits = []
    for name in names:
        result = run_ta(store, *binding, name, {"timeperiod": 20})
        edits.append(dict(kind=result["selectable_render_targets"][0]["kind"], action="create",
                          ta_result_ref=result["result_ref"]))
    edit = edits[0] if len(edits) == 1 else dict(kind="drawing_batch", action="create", edits=edits)
    prepared = store.prepare(*binding, "ta", edit)
    assert store.apply(binding[0], prepared["candidate_chart_session"])["apply_status"] == "applied"


def test_nine(store):
    binding = chart(store, True)
    result = run_chart_function(store, *binding, "nine_count", {"display_bars": 120})
    assert result["summary"]["returned_marks"] == 9
    batch = draw_many(store, binding[0], binding[-1], "nine", [
        dict(tool="nine_count", lookback_bars=120)])
    assert batch["status"] == batch["apply_status"] == "applied"
    assert batch["state_commit"] and batch["history_state"] == "awaiting_confirmation"


@pytest.mark.parametrize("bad", [dict(high=0), dict(close=50), dict(volume=-1), dict(volume=1)])
@pytest.mark.parametrize("module", ["server", "codex_server"])
def test_metrics(module, bad):
    rows = bars()
    if bad == {"volume": 1}:
        rows.append(dict(rows[-1], **bad))
    else:
        rows[-1].update(bad)
    assert asyncio.run(__import__(module).calc_metrics(rows)).isError


@pytest.mark.parametrize("name,params", [
    ("pivot_candidates", {}),
    ("regression_channel", dict(start_time=str(bars()[0]["time"]), end_time=str(bars()[-1]["time"]))),
    ("conditional_annotation", dict(annotation_kind="text_annotation", anchor_source={"kind": "high"},
        condition={"left": {"kind": "close"}, "op": "gt", "right": {"constant": 1}}, annotation_text="match")),
])
def test_shared_calculation(store, name, params):
    from tools.chart_functions import _calculate, ChartFunctionParameters
    binding = chart(store)
    expected = _calculate(store.chart_payload(binding[0]), name, ChartFunctionParameters(**params), candles=bars())
    result = run_chart_function(store, *binding, name, params)
    assert result["summary"] == expected["summary"]
    if name == "conditional_annotation":
        store.prepare(*binding, "annotate", dict(kind=result["kind"], action="create", result_ref=result["result_ref"]))


def test_quarter_tail(monkeypatch):
    from tools import fetch
    daily = bars()
    def history(symbol, limit, adjust):
        return daily if limit == 880 else daily[:110]
    monkeypatch.setattr(fetch, "fetch_stock_daily", history)
    results = [fetch._free_stock_candles_result("601899.XSHG", interval="quarter", interval_value=1,
               limit=n, adjust="none") for n in (10, 20, 30)]
    assert all(r["rows"][-1]["time"] == daily[-1]["time"] and not r["history_complete"] for r in results)
    assert all(r["available_range"]["end"] == daily[-1]["time"] and r["warning"] for r in results)


def test_receipt_and_capacity(store):
    from tools.lines import LineError
    binding = chart(store)
    ref = binding[0]
    for n in range(64):
        store.store_result(ref, revision=1, kind="test", result={"n": n})
    with pytest.raises(LineError, match="64.*独立图表"):
        store.store_result(ref, revision=1, kind="test", result={"n": 64})
    store.store_result(ref, revision=1, kind="test", result={"n": 0})
    prepared = store.prepare(*binding, "line", dict(kind="horizontal_line", action="create", price=22))
    token = prepared["candidate_chart_session"]
    pending = store.apply(ref, token)
    assert pending["state_commit"] and pending["history_state"] == "awaiting_confirmation"
    assert not pending["history_session"] and "get_chart_edit_status" in pending["receipt_guidance"]
    assert store.acknowledge(ref, token, rendered=False)["history_state"] == "unavailable"
    assert store.acknowledge(ref, token, rendered=True)["history_session"] == token


def test_anonymous_auth(monkeypatch):
    from tools.fetch import _classify_ftshare_error
    monkeypatch.delenv("FTSHARE_API_KEY", raising=False)
    for message in ["HTTP 401 invalid key", "HTTP 403"]:
        assert "本次请求未使用" in _classify_ftshare_error(RuntimeError(message))[1]


def test_old_status_cannot_confirm_a_different_revision(store):
    from tools.lines import LineError
    binding = chart(store)
    ref = binding[0]
    tokens = []
    for n in range(2):
        prepared = store.prepare(*binding, f"edit-{n}", dict(kind="horizontal_line", action="create", price=22+n))
        tokens.append(prepared["candidate_chart_session"])
        result = store.apply(ref, tokens[-1])
        binding = ref, result["current_revision"], result["current_chart_session"], binding[-1]
    old = store.status(ref, tokens[0])
    assert not old["current_edit"] and old["history_state"] == "unavailable"
    with pytest.raises(LineError, match="版本"):
        store.acknowledge(ref, tokens[0], rendered=True, rendered_revision=binding[1], rendered_session=binding[2])
    store.acknowledge(ref, tokens[1], rendered=True, rendered_revision=binding[1], rendered_session=binding[2])
    assert store.acknowledge(ref, tokens[1], rendered=False)["ui_receipt"] == "rendered"


@pytest.mark.parametrize("lag", [1, 2, 4])
def test_quarter_recent_truncation(monkeypatch, lag):
    from tools import fetch
    import time
    end = int(time.time())
    sample = bars() * 10
    daily = [dict(bar, time=end - (offset + offset // 5 * 2) * 86400)
             for offset, bar in enumerate(sample)][::-1]
    monkeypatch.setattr(fetch, "fetch_stock_daily", lambda symbol, limit, adjust:
                        daily[-limit:] if limit == 880 else daily[:-lag][-limit:])
    for n in (10, 20, 30):
        result = fetch._free_stock_candles_result("601899.SH", interval="quarter", interval_value=1,
                                                  limit=n, adjust="none")
        assert result["rows"][-1]["time"] == end
        assert result["rows"][-1]["close"] == daily[-1]["close"]
        assert result["history_complete"] and len(result["rows"]) == n


@pytest.mark.parametrize("message", ["permission required", "upgrade required"])
@pytest.mark.parametrize("configured", [False, True])
def test_permission_required_is_not_missing_key(monkeypatch, message, configured):
    from tools.fetch import _classify_ftshare_error
    monkeypatch.setenv("FTSHARE_API_KEY", "x" * 32 if configured else "")
    code, detail = _classify_ftshare_error(RuntimeError(f"HTTP 403 {message}"))
    assert code == "capability_limited"
    assert ("当前凭据" if configured else "匿名访问") in detail


def test_caller_calendar_dates_preserve_input_and_reject_ambiguous_time():
    from codex_runtime.analysis import import_candle_dates
    from core.rows import validate_rows

    sample = [dict(row, time=f"2026-12-{14+i}") for i, row in enumerate(bars()[:3])]
    prepared = import_candle_dates(sample, "day")
    assert sample[0]["time"] == "2026-12-14"
    assert [r["time"] for r in validate_rows(prepared)] == [1797177600 + i * 86400 for i in range(3)]
    assert import_candle_dates(bars(), "minute") == bars()
    with pytest.raises(ValueError, match="Unix seconds"):
        import_candle_dates(sample, "minute")
    for invalid in ["2026-02-29", "2026-12-14T09:30", "2026-1-1"]:
        with pytest.raises(ValueError):
            import_candle_dates([*sample, dict(sample[0], time=invalid)], "day")
    with pytest.raises(ValueError, match="conflicting"):
        import_candle_dates([dict(sample[0], date="2026-12-13")], "day")

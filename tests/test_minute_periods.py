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


@pytest.mark.parametrize(("step", "per_half"), [(15, 8), (20, 6), (40, 3)])
def test_verified_intervals_restart_at_each_session_and_match_ohlcv(step, per_half):
    source_step = 15 if step == 15 else 5
    starts = [stamp(day, h, m) for day in (17, 18) for h, m in ((9, 30), (13, 0))]
    rows = [row for start in starts for row in bars(start, source_step, 120 // source_step)]
    result = _mainland_minute_bars(rows, source_step=source_step, step=step, closed_at=stamp(18, 15, 0))
    assert len(result) == len(starts) * per_half
    for index, start in enumerate(starts):
        actual = result[index * per_half:(index + 1) * per_half]
        assert [row["open_time"] for row in actual] == list(range(start, start + 7200, step * 60))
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

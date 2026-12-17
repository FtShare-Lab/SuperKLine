"""Latest indicator values shared by chart analysis and read-only batch scans."""
from typing import Any
from core.calc import (DEFAULT_KDJ, series_ma, series_vol_ma, series_macd, series_kdj,
                       series_boll, series_rsi, series_atr, series_vwap)


def _latest(mapping, timestamp):
    value = mapping.get(timestamp)
    return float(value) if value is not None else None


def indicator_last(
    rows: list[dict[str, Any]],
    indicators: list[str],
    *,
    ma_periods: list[int],
    rsi_period: int,
    boll_period: int,
    boll_std: float,
    volume_ma: int,
    atr_period: int,
) -> dict[str, Any]:
    timestamp = int(rows[-1]["time"])
    result: dict[str, Any] = {}
    if "ma" in indicators:
        result["ma"] = {
            name: value
            for name, values in series_ma(rows, ma_periods).items()
            if (value := _latest(values, timestamp)) is not None
        }
    if "vol" in indicators:
        result["volume"] = float(rows[-1].get("volume") or 0.0)
        result["volume_ma"] = _latest(series_vol_ma(rows, volume_ma), timestamp)
    if "macd" in indicators:
        result["macd"] = {
            name: _latest(values, timestamp)
            for name, values in series_macd(rows).items()
        }
    if "kdj" in indicators:
        result["kdj"] = {
            name: _latest(values, timestamp)
            for name, values in series_kdj(rows, *DEFAULT_KDJ).items()
        }
    if "boll" in indicators:
        result["boll"] = {
            name: _latest(values, timestamp)
            for name, values in series_boll(rows, boll_period, boll_std).items()
        }
    if "rsi" in indicators:
        result["rsi"] = _latest(series_rsi(rows, rsi_period), timestamp)
    if "atr" in indicators:
        result["atr"] = _latest(series_atr(rows, atr_period), timestamp)
    if "vwap" in indicators:
        result["vwap"] = _latest(series_vwap(rows), timestamp)
    return result

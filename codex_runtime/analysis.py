"""Provider-neutral analysis and Codex chart payload construction."""
from __future__ import annotations

from datetime import date
import math
import re
from typing import Any

from core.adjustment import adjustment_error, normalize_adjustment
from core.calc import (DEFAULT_ATR_PERIOD, DEFAULT_BOLL_PERIOD, DEFAULT_BOLL_STD,
                       DEFAULT_MA_PERIODS, DEFAULT_RSI_PERIOD, DEFAULT_VOLUME_MA)
from core.rows import validate_rows
from core.indicator_snapshot import indicator_last
from core.symbol_identity import resolve_identity
from tools.calc import AVAILABLE_METRICS, run_calc_metrics
from tools.draw import draw_kline
from tools.ftshare_pattern_replay import FtSharePattern, add_pattern_annotations, resolve_pattern
from tools.fetch import _canonical_market_symbol, fetch_candles, fetch_chart_window, search_symbols

SUPPORTED_INTERVALS = ("minute", "day", "week", "month", "quarter", "year")
SUPPORTED_INDICATORS = frozenset({"ma", "vol", "macd", "kdj", "boll", "rsi", "atr", "vwap"})
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,15}(?:\.[A-Z]{2,6})?$", re.IGNORECASE)


def validate_interval(value: Any) -> tuple[str | None, dict[str, Any] | None]:
    interval = str(value or "").strip().lower()
    if interval in SUPPORTED_INTERVALS:
        return interval, None
    return None, {"error": "unsupported_interval", "message": f"不支持的 K 线周期“{value}”。",
                  "supported_intervals": list(SUPPORTED_INTERVALS)}


def resolve_symbol(value: Any) -> tuple[str | None, str | None, dict[str, Any] | None]:
    return resolve_identity(value, search=search_symbols, canonicalize=_canonical_market_symbol)


def normalized_indicators(values: list[str] | None) -> tuple[list[str], list[str]]:
    requested = [str(value).strip().lower() for value in (values or ["ma", "vol", "macd"])]
    return (list(dict.fromkeys(value for value in requested if value in SUPPORTED_INDICATORS)),
            list(dict.fromkeys(value for value in requested if value not in SUPPORTED_INDICATORS)))


def normalized_ma_periods(values: list[int] | None) -> list[int]:
    periods = [int(value) for value in (values or DEFAULT_MA_PERIODS)]
    if not 1 <= len(periods) <= 8 or any(period < 2 or period > 400 for period in periods):
        raise ValueError("ma_periods must contain 1-8 values between 2 and 400")
    return list(dict.fromkeys(periods))



def support_resistance_marks(metrics: dict[str, Any]) -> list[dict[str, Any]]:
    marks: list[dict[str, Any]] = []
    levels = metrics.get("support_resistance")
    if not isinstance(levels, dict): return marks
    for kind, label, color in (("support", "支撑", "success"), ("resistance", "压力", "danger")):
        for index, level in enumerate(levels.get(kind, [])[:5] if isinstance(levels.get(kind), list) else []):
            try:
                price, stamp = float(level["price"]), int(level["last_time"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isfinite(price) and stamp > 0:
                marks.append({"id": f"{kind}:{stamp}:{index}", "time": stamp, "price": round(price, 2),
                              "text": f"{label} {price:.2f}", "color": color})
    return marks


def import_candle_dates(rows: list[dict[str, Any]], interval: str) -> list[dict[str, Any]]:
    """Route ISO dates through the same +08:00 calendar gate as date/trade_date."""
    result = []
    for index, row in enumerate(rows):
        value = row.get("time")
        if isinstance(value, str) and "-" in value:
            if interval == "minute":
                raise ValueError("Minute candles require Unix seconds, not calendar dates")
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError(f"rows[{index}].time requires Unix seconds or YYYY-MM-DD")
            date.fromisoformat(value)
            if any(row.get(k) not in (None, "", value) for k in ("date", "trade_date", "timestamp", "ts", "ts_millis", "ts_millis_open")):
                raise ValueError(f"rows[{index}] contains conflicting time fields")
            row = {**row, "time": None, "date": value}
        result.append(row)
    return result


def analyze_rows(rows: list[dict[str, Any]], *, symbol: str, name: str | None, interval: str, limit: int,
                 adjust: str, indicators: list[str] | None, metrics: list[str] | None,
                 mark_support_resistance: bool, ma_periods: list[int] | None, rsi_period: int,
                 boll_period: int, boll_std: float, volume_ma: int, atr_period: int,
                 data_source: str | None, data_source_url: str | None = None,
                 security_workspace: dict[str, Any] | None = None, compact: bool = False,
                 ftshare_pattern: FtSharePattern | None = None) -> dict[str, Any]:
    replay = None
    if ftshare_pattern is not None:
        selected, replay = resolve_pattern(ftshare_pattern, rows, symbol, interval=interval, adjust=adjust)
        fetched_count = len(rows)
    else:
        normalized = validate_rows(rows, min_len=2)
        selected = normalized[-max(2, min(int(limit), 4000)):]
        fetched_count = len(normalized)
    plain = (compact and not indicators) or (replay is not None and indicators == [])
    active, unknown = ([], []) if plain else normalized_indicators(indicators)
    periods = normalized_ma_periods(ma_periods)
    requested_metrics = [str(value).lower() for value in metrics] if metrics is not None else ([] if compact else ["rsi"])
    if mark_support_resistance and "support_resistance" not in requested_metrics: requested_metrics.append("support_resistance")
    metric_data = {} if compact and not requested_metrics else run_calc_metrics(selected, metrics=requested_metrics, rsi_period=rsi_period, boll_period=boll_period,
                                   boll_std=boll_std, atr_period=atr_period, volume_ma=volume_ma, ma_periods=periods)
    marks = support_resistance_marks(metric_data) if (mark_support_resistance or "support_resistance" in requested_metrics) else []
    source = str(data_source or "external").strip()[:120] or "external"
    payload = draw_kline(selected, indicators=active, indicators_explicit=compact or indicators is not None, ma_periods=periods,
                         marks=marks, security_workspace=security_workspace, symbol=symbol, name=name or symbol,
                         data_source=source, data_source_url=data_source_url, interval=interval, boll_period=boll_period,
                         boll_std=boll_std, volume_ma=volume_ma, rsi_period=rsi_period, atr_period=atr_period)
    payload["adjust"] = adjust
    if replay is not None and ftshare_pattern is not None:
        payload = add_pattern_annotations(payload, replay, ftshare_pattern)
    previous, latest = float(selected[-2]["close"]), dict(selected[-1])
    latest["change"] = round(float(latest["close"]) - previous, 6)
    latest["change_pct"] = round((float(latest["close"]) / previous - 1) * 100, 4) if previous else None
    return {"ok": True, "workflow": "codex_analyze_chart", "provider_mode": "external", "symbol": symbol,
            "name": name or symbol, "interval": interval, "adjust": adjust, "source": source, "status": "provided",
            "count": len(selected), "fetched_count": fetched_count, "freshness": "provided_by_caller",
            **({"interval_value": 15, "shape_import": replay} if replay is not None else {}),
            "latest": latest, "indicator_last": indicator_last(selected, active, ma_periods=periods, rsi_period=rsi_period,
            boll_period=boll_period, boll_std=boll_std, volume_ma=volume_ma, atr_period=atr_period), "metrics": metric_data,
            "chart": {"type": "kline", "interval": interval, "rows": selected, "indicators": active,
                      "ma_periods": periods, "marks": marks,
                      "range": {"start": int(selected[0]["time"]), "end": int(selected[-1]["time"])}},
            "chart_payload": payload, "warnings": ([f"ignored unsupported indicators: {', '.join(unknown)}"] if unknown else []) + metric_data.get("warnings", [])}


def analyze_symbol(symbol: str, *, interval: str = "day", interval_value: int = 1, session_count: int | None = None,
                   limit: int = 220, adjust: str = "none", indicators: list[str] | None = None,
                   metrics: list[str] | None = None, mark_support_resistance: bool = False,
                   ma_periods: list[int] | None = None, rsi_period: int = DEFAULT_RSI_PERIOD,
                   boll_period: int = DEFAULT_BOLL_PERIOD, boll_std: float = DEFAULT_BOLL_STD,
                   volume_ma: int = DEFAULT_VOLUME_MA, atr_period: int = DEFAULT_ATR_PERIOD, display_window: dict[str, str] | None = None) -> dict[str, Any]:
    effective_adjust = normalize_adjustment(adjust)
    if effective_adjust is None: return adjustment_error()
    valid_interval, error = validate_interval(interval)
    if error: return {"ok": False, **error}
    resolved, name, symbol_error = resolve_symbol(symbol)
    if symbol_error: return {"ok": False, **symbol_error}
    fetched = fetch_chart_window(resolved or symbol, valid_interval, interval_value, effective_adjust, display_window) if display_window is not None else fetch_candles(resolved or symbol, interval=valid_interval or "day", interval_value=interval_value,
                            session_count=session_count, limit=min(4000, max(2, int(limit))), adjust=effective_adjust)
    if not fetched.get("ok"): return fetched
    if display_window is not None:
        limit = len(fetched["rows"])
    result = analyze_rows(list(fetched.get("rows") or []), symbol=str(fetched.get("symbol") or resolved or symbol),
                          name=str(fetched.get("name") or name or symbol), interval=valid_interval or "day", limit=limit,
                          adjust=str(fetched.get("adjust") or effective_adjust), indicators=indicators, metrics=metrics,
                          mark_support_resistance=mark_support_resistance, ma_periods=ma_periods, rsi_period=rsi_period,
                          boll_period=boll_period, boll_std=boll_std, volume_ma=volume_ma, atr_period=atr_period,
                          data_source=str(fetched.get("source") or "ftshare"), data_source_url=fetched.get("source_url"))
    if display_window is not None:
        result["chart_payload"].update(range_key="custom", display_window=display_window)
    result["chart_payload"]["interval_value"] = fetched.get("interval_value", interval_value)
    if valid_interval == "minute":
        result["chart_payload"]["minute_session_count"] = fetched.get("available_sessions")
    result["chart_payload"].setdefault("data_meta", {}).update({
        key: fetched[key] for key in ("source_interval_value", "timestamp_convention", "exchange_timezone",
                                    "instrument_type", "volume_unit", "volume_adjustment", "price_adjustment") if key in fetched
    })
    analysis_warnings = result.get("warnings", [])
    result.update({key: fetched.get(key) for key in ("updated_at", "as_of", "exchange_timezone", "freshness", "status", "notice", "warnings", "instrument_type", "volume_unit", "volume_adjustment", "price_adjustment", "timestamp_convention", "history_complete", "history_start", "history_end", "coverage_reason", "source_symbol", "requested_count", "requested_symbol", "resolved_symbol", "fallback_from", "fallback_reason", "bar_time_convention", "trading_date", "data_freshness") if key in fetched})
    result["warnings"] = list(fetched.get("warnings") or []) + analysis_warnings
    result["fetched_count"] = len(fetched.get("rows") or [])
    return result


__all__ = ["AVAILABLE_METRICS", "analyze_rows", "analyze_symbol", "fetch_candles", "resolve_symbol", "search_symbols", "validate_interval"]

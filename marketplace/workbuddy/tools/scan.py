"""Bounded, read-only multi-symbol snapshots; no chart publication or storage access."""
from concurrent.futures import ThreadPoolExecutor
from core.usage_metrics import record as record_usage
from typing import Annotated, Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

from core.adjustment import AdjustmentInput, normalize_adjustment
from core.calc import DEFAULT_MA_PERIODS
from core.indicator_snapshot import indicator_last
from core.rows import validate_rows
from tools.calc import run_calc_metrics
from tools.fetch import _canonical_market_symbol


INSPECTION_MA_PERIODS = (5, 10, 20, 30, 60)

def inspection_signals(close, ma, rsi, *, available_bars=None):
    """Descriptive conditions, not a purchase score or implicit ranking."""
    import math
    if isinstance(rsi, dict): rsi = rsi.get("value")
    def valid(value): return type(value) in (int, float) and math.isfinite(value)
    complete = all(valid(ma.get(f"ma{p}")) for p in INSPECTION_MA_PERIODS) and valid(close)
    trend = "insufficient_history" if available_bars is None or available_bars < 60 else "unavailable"
    if complete:
        trend = "bullish_alignment" if close > max(ma[f"ma{p}"] for p in (5, 10, 20, 30, 60)) and ma["ma20"] > ma["ma30"] > ma["ma60"] else "below_all" if close < min(ma[f"ma{p}"] for p in (5, 10, 20, 30, 60)) else "mixed"
    position = "unknown" if not valid(close) or not valid(ma.get("ma60")) else "above_ma60" if close > ma["ma60"] else "below_ma60" if close < ma["ma60"] else "at_ma60"
    return {"trend": trend, "position": position, "temperature": "unknown" if not valid(rsi) else "overbought" if rsi > 70 else "oversold" if rsi < 30 else "neutral", "rsi": rsi,
            "trend_requirement": {"required_bars": 60, "available_bars": available_bars,
                "ma_periods": list(INSPECTION_MA_PERIODS),
                "missing_periods": [p for p in INSPECTION_MA_PERIODS if not valid(ma.get(f"ma{p}"))],
                "reason": "ready" if complete else "insufficient_bars" if available_bars is None or available_bars < 60 else "indicator_unavailable"}}


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbols: Annotated[list[Annotated[str, Field(min_length=1, max_length=80)]], Field(min_length=1, max_length=50)]
    interval: Literal["day", "week", "month", "quarter", "year"] = "day"
    limit: Annotated[int, Field(ge=2, le=1000)] = 80
    adjust: AdjustmentInput = "none"
    indicators: list[Literal["ma", "vol", "macd", "kdj", "boll", "rsi", "atr", "vwap"]] = Field(default_factory=lambda: ["ma"], max_length=8)
    metrics: list[Literal["rsi", "bollinger", "atr"]] = Field(default_factory=lambda: ["rsi"], max_length=3)
    ma_periods: Annotated[list[Annotated[int, Field(ge=2, le=400)]], Field(min_length=1, max_length=8)] = Field(default_factory=lambda: list(DEFAULT_MA_PERIODS))
    rsi_period: Annotated[int, Field(ge=2, le=100)] = 14
    boll_period: Annotated[int, Field(ge=2, le=200)] = 20
    boll_std: Annotated[float, Field(ge=0.5, le=5)] = 2
    atr_period: Annotated[int, Field(ge=2, le=100)] = 14
    volume_ma: Annotated[int, Field(ge=2, le=200)] = 20
    compact: bool = Field(default=False, strict=True, description="Return close, requested MAs, RSI, source, dates and warnings; shared_success_metadata applies only to successful rows. Errors and input_indices stay row-local.")
    page_size: Annotated[int, Field(ge=1, le=50, strict=True)] | None = Field(default=None,
        description="Optional first-page size for results. Continue with read_data_result, without fetching again.")
    concurrency: Annotated[int, Field(ge=1, le=4)] = 2


def scan_symbols(request: ScanRequest, *, fetch: Callable, resolve: Callable) -> dict[str, Any]:
    """Resolve/deduplicate once, retain input order, and isolate individual failures.

    The provider's own retry/source policy is preserved. This layer neither
    retries nor probes other symbols, periods or providers after a rejection.
    """
    jobs: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(request.symbols):
        # Explicit aliases are normalized before local-directory lookup. A bare
        # numeric code must still be resolved rather than guessing its market.
        symbol, name, error = resolve(_canonical_market_symbol(raw))
        canonical = _canonical_market_symbol(symbol or raw)
        key = canonical if not error else "invalid:" + raw.strip().upper()
        if key in jobs:
            jobs[key]["input_indices"].append(index)
        else:
            jobs[key] = {"symbol": canonical, "name": name or canonical,
                         "input_indices": [index], "resolution_error": error}

    options = {key: getattr(request, key) for key in ("rsi_period", "boll_period", "boll_std", "atr_period", "volume_ma")}
    periods = list(dict.fromkeys(request.ma_periods))
    indicators, metrics = list(dict.fromkeys(request.indicators)), list(dict.fromkeys(request.metrics))
    adjust = normalize_adjustment(request.adjust)

    def analyze(job):
        identity = {key: job[key] for key in ("symbol", "name", "input_indices")}
        if job["resolution_error"]:
            return {**identity, **job["resolution_error"], "ok": False}
        try:
            fetched = fetch(job["symbol"], interval=request.interval, limit=request.limit, adjust=adjust)
            if not fetched.get("ok"):
                return {**identity, "ok": False, "error": fetched.get("error") or "fetch_failed",
                        "message": fetched.get("message") or "行情不可用，请检查标的、数据源权限或稍后重试。"}
            actual = _canonical_market_symbol(fetched.get("symbol") or job["symbol"])
            if actual != job["symbol"]:
                return {**identity, "ok": False, "error": "symbol_identity_mismatch", "message": "行情标的与请求不一致，未用于扫描。"}
            effective_adjust = normalize_adjustment(fetched.get("adjust"))
            if effective_adjust is None:
                return {**identity, "ok": False, "error": "invalid_adjustment_metadata", "message": "数据源未返回有效复权口径。"}
            rows = validate_rows(list(fetched.get("rows") or [])[-request.limit:], min_len=2)
            values = indicator_last(rows, indicators, ma_periods=periods, **options)
            # Inspection has a fixed, disclosed rule independent of requested output MAs.
            inspection_ma = values.get("ma", {}) if "ma" in indicators and all(p in periods for p in INSPECTION_MA_PERIODS) else indicator_last(
                rows, ["ma"], ma_periods=list(INSPECTION_MA_PERIODS), **options).get("ma", {})
            # Empty metrics must mean no metrics, not calc_metrics' all-metrics default.
            calculated = run_calc_metrics(rows, metrics=metrics, ma_periods=periods, **options) if metrics else {}
            compact = {}
            for key in metrics:
                value = dict(calculated.get(key) or {})
                if key == "rsi":
                    value = {k: value[k] for k in ("period", "last") if k in value}
                compact[key] = value
            missing = []
            needed = []
            if "ma" in indicators: needed.extend((f"ma{p}", p) for p in periods)
            if "rsi" in indicators or "rsi" in metrics: needed.append(("rsi", request.rsi_period + 1))
            if "macd" in indicators: needed.append(("macd", 34))
            if "kdj" in indicators: needed.append(("kdj", 13))
            if "boll" in indicators or "bollinger" in metrics: needed.append(("boll", request.boll_period))
            if "atr" in indicators or "atr" in metrics: needed.append(("atr", request.atr_period + 1))
            if "vol" in indicators: needed.append(("volume_ma", request.volume_ma))
            missing = [name for name, count in needed if len(rows) < count]
            latest = {key: rows[-1][key] for key in ("time", "close")}
            previous = float(rows[-2]["close"])
            latest["change_pct"] = round((float(latest["close"]) / previous - 1) * 100, 4) if previous else None
            warnings = list(fetched.get("warnings") or [])
            if missing: warnings.append("insufficient_indicator_history: " + ", ".join(missing))
            if effective_adjust != adjust: warnings.append("requested_adjustment_not_applied")
            return {**identity, "ok": True, "symbol": fetched.get("symbol") or job["symbol"],
                    "name": fetched.get("name") or job["name"], "count": len(rows),
                    "adjust": effective_adjust, "source": fetched.get("source"), "status": fetched.get("status"),
                    "as_of": fetched.get("as_of"), "freshness": fetched.get("freshness"),
                    "latest": latest, "indicator_last": values, "metrics": compact,
                    "inspection": inspection_signals(latest["close"], inspection_ma, compact.get("rsi", {}).get("last", values.get("rsi")), available_bars=len(rows)),
                    "history_complete": fetched.get("history_complete"), "data_freshness": fetched.get("data_freshness"),
                    "bar_time_convention": fetched.get("bar_time_convention"), "fallback_from": fetched.get("fallback_from"),
                    "fallback_reason": fetched.get("fallback_reason"), "warnings": warnings}
        except Exception:
            # Exceptions can contain request headers or signed URLs. Keep only
            # a safe actionable message; provider-declared errors remain above.
            return {**identity, "ok": False, "error": "scan_symbol_failed",
                    "message": "该标的获取或计算失败，请检查行情服务，或单独分析该标的以定位问题。"}

    with ThreadPoolExecutor(max_workers=request.concurrency) as executor:
        results = list(executor.map(analyze, jobs.values()))
    if request.compact:
        results = [_compact_row(row) if row["ok"] else row for row in results]
    success = sum(item["ok"] for item in results)
    if success:
        record_usage("scan")
    report = {"ok": success > 0, "workflow": "read_only_symbol_scan", "chart_changed": False,
            "input_count": len(request.symbols), "unique_count": len(results),
            "duplicate_count": len(request.symbols) - len(results), "success_count": success,
            "failure_count": len(results) - success, "partial": 0 < success < len(results),
            "parameters": {"interval": request.interval, "limit": request.limit, "adjust": adjust,
                           "indicators": indicators, "metrics": metrics, "ma_periods": periods, **options},
            "results": results}
    if request.compact:
        shared = _extract_shared_metadata(results)
        if shared:
            report["shared_success_metadata"] = shared
    if request.page_size is not None:
        from core.result_pages import paged_result
        return paged_result(report, array_limit=request.page_size, array_path="results")
    return report


def _compact_row(row):
    keep = ("ok", "symbol", "input_indices", "source", "adjust", "as_of", "status", "freshness", "fallback_from", "fallback_reason", "warnings")
    return {**{k: row[k] for k in keep if row.get(k) is not None and row[k] != []},
            "time": row["latest"]["time"], "close": row["latest"]["close"],
            "ma": row["indicator_last"].get("ma", {}), "rsi": row["inspection"]["rsi"]}

def _extract_shared_metadata(results):
    successes = [row for row in results if row["ok"]]
    if len(successes) < 2:
        return {}
    shared = {}
    for key in ("source", "adjust", "as_of", "status", "freshness", "time"):
        value = successes[0].get(key)
        if value is not None and all(row.get(key) == value for row in successes):
            shared[key] = value
            for row in successes:
                del row[key]
    return shared

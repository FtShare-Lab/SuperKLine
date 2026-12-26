"""Bounded, read-only comparison overlays shared by the three chart hosts."""
from datetime import datetime
from zoneinfo import ZoneInfo

from core.adjustment import normalize_adjustment
from core.rows import validate_rows


def _returns(primary, series, minute):
    # Do not forward-fill a suspended security for ranking. Both endpoints
    # must have a real close on every exchange.
    prices = []
    for item in [primary, *series]:
        symbol = item["symbol"]
        zone = ZoneInfo(item.get("exchange_timezone") or (
            "America/New_York" if symbol.endswith(".US") or symbol in ("100.NDX","100.SPX","100.DJI","100.DJIA")
            else "Asia/Shanghai"))
        prices.append({row["time"] if minute else datetime.fromtimestamp(row["time"], zone).date().isoformat():
                       row["close"] for row in item["rows"] if row["close"] > 0})
    common = set(prices[0]).intersection(*prices[1:])
    if len(common) < 2:
        return {"ok": False, "error": "insufficient_shared_dates"}
    start, end = min(common), max(common)
    ranking = [{"symbol": item["symbol"], "name": item["name"],
                "change_pct": round((values[end] / values[start] - 1) * 100, 4)}
               for item, values in zip([primary, *series], prices)]
    return {"ok": True, "start": start, "end": end, "common_bars": len(common),
            "ranking": sorted(ranking, key=lambda item: -item["change_pct"])}


def attach_comparisons(data, symbols, *, resolve_symbol, fetch_candles, interval_value=1, session_count=None, limit=220):
    """Keep primary candles and drawing authority separate from read-only peers."""
    if not symbols or not data.get("ok"):
        return
    series, outcomes = [], []
    seen = {str(data["symbol"]).upper()}
    data["comparisons"] = outcomes
    for raw in symbols:
        item = {"requested": raw, "ok": False}
        outcomes.append(item)
        try:
            symbol, name, error = resolve_symbol(raw.strip())
            if error or not symbol:
                item["error"] = (error or {}).get("error") or "symbol_not_found"
                continue
            item["symbol"] = symbol
            if symbol.upper() in seen:
                item["error"] = "duplicate_symbol"
                continue
            seen.add(symbol.upper())
            peer = fetch_candles(symbol, interval=data["interval"], interval_value=interval_value,
                                 session_count=session_count, limit=limit, adjust=data["adjust"])
            if not peer.get("ok"):
                item["error"] = peer.get("error") or "comparison_unavailable"
                continue
            if (peer.get("symbol") or symbol).upper() != symbol.upper() or (
                    normalize_adjustment(peer.get("adjust", data["adjust"])) != data["adjust"]
                    or peer.get("interval", data["interval"]) != data["interval"]
                    or data["interval"] == "minute" and peer.get("interval_value") != interval_value):
                item["error"] = "comparison_metadata_mismatch"
                continue
            rows = validate_rows(peer["rows"], min_len=2)[-limit:]
            label = next((v for v in (peer.get("name"), name) if v and v != symbol), symbol)
            series.append(dict(symbol=symbol, name=label, rows=rows, interval=data["interval"],
                               interval_value=interval_value if data["interval"] == "minute" else 1,
                               exchange_timezone=peer.get("exchange_timezone"), visible=True))
            item.update(ok=True, name=label, count=len(rows), source=peer.get("source"),
                        last_time=rows[-1]["time"], last_close=rows[-1]["close"])
        except Exception:
            item["error"] = "comparison_unavailable"
    if series:
        from core.usage_metrics import record as record_usage
        record_usage("compare")
        data["chart_payload"]["chartCommands"].append({"type": "SET_COMPARISON_SERIES", "series": series})

        primary = dict(symbol=data["symbol"], name=data.get("name") or data["symbol"],
                       exchange_timezone=data.get("exchange_timezone"), rows=data["chart"]["rows"])
        try:
            data["comparison_period"] = _returns(primary, series, data["interval"] == "minute")
        except (ValueError, KeyError, OSError, OverflowError, TypeError):
            data["comparison_period"] = {"ok": False, "error": "invalid_comparison_calendar"}

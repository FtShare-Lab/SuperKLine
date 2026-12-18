"""Public MCP response projection. A read never grants write permission."""


def context_response(data, *, summary):
    status = data.get("source_status") or {}
    guarded = data.get("guarded_apply_supported", data.get("edit_capability") == "guarded")
    action = status.get("next_action", "read_fresh_context")
    if not guarded:
        action = "observation_only"
    elif data.get("state") != "ready" or data.get("observation_stability", {}).get("stable") is False:
        action = "read_fresh_context"
    elif data.get("source_chart_session") and (not status or status.get("phase") == "aligned" or status.get("reason") == "not_checked"):
        action = "prepare_chart_edit"
    guidance = {"next_action": action, "note": "source_status.edit_authorized refers only to the source handoff. Guarded preparation checks the current chart and revision separately."}
    if data.get("conversation_parked"):
        guidance["drawing_delivery"] = "on_return_to_this_conversation"
    if not summary:
        return {**data, "detail": "full", "edit_guidance": guidance}
    keys = ("ok", "context_ref", "revision", "source_chart_session", "symbol", "interval", "interval_value",
            "adjust", "state", "selected_drawing_id", "selected_drawing_status", "drawing_workflow", "conversation_parked",
            "guarded_apply_supported", "edit_capability", "source_status", "observation_stability")
    return {**{key: data[key] for key in keys if key in data}, "detail": "summary", "edit_guidance": guidance}


def candle_page(observation, page_size):
    """Page one immutable observation. Never repeat observation or market I/O for later pages."""
    from core.result_pages import paged_result
    from tools.exchange_time import exchange_clock

    columns = ["time", "open", "high", "low", "close", "volume"]
    zone, basis = exchange_clock(observation.get("symbol"))
    return paged_result({**context_response(observation, summary=True), "detail": "ohlcv",
        "columns": columns, "order": "ascending", "time_unit": "unix_seconds",
        "timezone": zone.key, "timezone_basis": basis, "scope": "loaded",
        "total_rows": len(observation["candles"]),
        "rows": [[row[k] for k in columns] for row in observation["candles"]]},
        array_limit=page_size, array_path="rows")

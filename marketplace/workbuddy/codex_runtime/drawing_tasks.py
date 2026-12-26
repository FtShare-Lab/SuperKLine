"""Codex transport for the shared multi-drawing request contract."""
from copy import deepcopy
from core.usage_metrics import record as record_usage

from codex_runtime.functions import run_chart_function
from tools.drawing_requests import DrawingRequest, analysis_for, request_edits, candidate_diagnostic
from tools.lines import LineError


def draw_many(store, context_ref, symbol, request_id, drawings):
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100 or not isinstance(drawings, list) or not 1 <= len(drawings) <= 8:
        raise LineError("invalid_drawing_task", "绘图任务需要稳定编号及1至8个图形。")
    requests = [r if isinstance(r, DrawingRequest) else DrawingRequest.model_validate(r) for r in drawings]
    if sum(3 if r.tool == "box_levels" else 1 for r in requests) > 8:
        raise LineError("drawing_task_too_large", "一次最多生成8个图形，箱体与上下沿占3个。")
    state = store._state(context_ref)
    intent = {"symbol": symbol, "drawings": [r.model_dump(exclude={"extend_to_latest"} if r.extend_to_latest is None else set()) for r in requests]}
    previous = state.drawing_tasks.get(request_id)
    if previous:
        if previous["intent"] != intent:
            raise LineError("request_conflict", "同一绘图任务编号的参数不同。")
        result = deepcopy(previous["result"])
        result.pop("chart_payload", None)
        return {**result, "replayed": True, "record_is_historical": True}
    if len(state.drawing_tasks) >= 128:
        raise LineError("drawing_task_capacity", "绘图任务记录已满。")
    if str(symbol).casefold() != str(state.payload.get("symbol")).casefold():
        raise LineError("drawing_task_symbol_changed", "当前图不是指定标的。")
    binding = {"context_ref": context_ref, "expected_revision": state.revision,
               "chart_session": state.chart_session, "symbol": symbol}
    edits, items = [], []
    for request in requests:
        function, parameters, kind = analysis_for(request)
        result = run_chart_function(store, **binding, function=function, parameters=parameters)
        summary = result["summary"]
        children = request_edits(request, result, kind)
        item = {"tool": request.tool, "status": "selected" if children else "no_candidate", "object_count": len(children)}
        if request.tool == "abc" and children:
            selected = summary["candidates"][request.candidate_number - 1]
            item["interpretation"] = selected.get("interpretation", {"selection_source": "automatic_geometry_rule", "elliott_wave_validated": False, "wave_completion": "not_determined"})
        items.append(item)
        if not children:
            item["diagnostic"] = candidate_diagnostic(request, summary)
            if summary.get("limitations"):
                item["limitations"] = summary["limitations"]
        edits.extend(children)
    result = {"ok": True, "status": "no_candidate", "chart_modified": False, "items": items}
    if edits:
        prepared = store.prepare(**binding, request_id="multi:" + request_id,
                                 edit={"kind": "drawing_batch", "action": "create", "edits": edits})
        applied = store.apply(context_ref, prepared["chart_session"])
        offset = 0
        for item in items:
            count = item["object_count"]
            if count:
                objects = prepared["object"]["objects"][offset:offset + count]
                ids = [obj.get("id") for obj in objects]
                warnings = [{**w, "object_id": obj["id"]} for obj in objects for w in obj.get("warnings", [])]
                if warnings:
                    item["warnings"] = warnings
                item.update(status="applied", object_id=ids[0], object_ids=ids)
                offset += count
        result.update(status="applied", apply_status=applied["apply_status"], state_commit=applied["state_commit"],
                      history_state=applied["history_state"], chart_modified=True, context_ref=context_ref,
                      candidate_chart_session=prepared["chart_session"], chart_payload=applied["chart_payload"],
                      confirmation_scope="server_state_and_optional_ui_receipt_not_pixels", ui_receipt=applied["ui_receipt"], render_verified=False)
    if result.get("chart_modified") is True:
        record_usage("draw")
    cached = deepcopy(result)
    cached.pop("chart_payload", None)
    state.drawing_tasks[request_id] = {"intent": intent, "result": cached}
    return result

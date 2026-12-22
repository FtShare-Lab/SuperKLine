"""One bound drawing task, one guarded application, per-tool outcomes."""
from __future__ import annotations
from core.usage_metrics import record as record_usage

from hashlib import sha256
import json
import os


import chart_service
from tools.chart_context import read_chart_context
from tools.chart_functions import run_function
from tools.chart_edits import ChartEdit, prepare_chart_edit
from tools.chart_applications import request_chart_apply, wait_for_chart_receipt
from tools.lines import LineError


from tools.drawing_requests import DrawingRequest, analysis_for, request_edits, candidate_diagnostic

async def draw_many(context_ref, symbol, request_id, drawings, *, wait_ms=5000):
    """Idempotent task. No data fetching or automatic cross-view rebinding."""
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100 or any(ord(c) < 32 for c in request_id):
        raise LineError("invalid_request_id", "绘图任务需要稳定的请求编号。")
    if not isinstance(drawings, list) or not 1 <= len(drawings) <= 8:
        raise LineError("invalid_drawing_task", "一次绘图任务支持1至8个图形。")
    if type(wait_ms) is not int or not 0 <= wait_ms <= 5000:
        raise LineError("invalid_drawing_wait", "绘图等待时间超出允许范围。")
    requests = [r if isinstance(r, DrawingRequest) else DrawingRequest.model_validate(r) for r in drawings]
    if sum(3 if r.tool == "box_levels" else 1 for r in requests) > 8:
        raise LineError("drawing_task_too_large", "一次最多生成8个图形，箱体与上下沿占3个。")
    # Validate the reference before using it as a directory component, including replays.
    from tools.chart_applications import application_path
    directory = application_path(context_ref, "a" * 32).parent.parent / "tasks"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / (sha256(request_id.encode()).hexdigest() + ".json")
    intent = {"symbol": symbol, "drawings": [r.model_dump(exclude={"extend_to_latest"} if r.extend_to_latest is None else set()) for r in requests]}
    lock = path.with_suffix(".lock")
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise LineError("drawing_task_busy", "该绘图任务正在处理，请稍后核对原任务。") from None
    os.close(descriptor)
    try:
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["intent"] != intent:
                raise LineError("request_conflict", "同一任务编号的绘图要求已改变，未重复执行。")
            if record.get("result"):
                return {**record["result"], "replayed": True, "record_is_historical": True}
            if not record.get("candidate"):
                raise LineError("drawing_task_outcome_unknown", "原任务结果尚不确定，未重复创建图形。")
        else:
            if sum(1 for _ in directory.glob("*.json")) >= 128:
                raise LineError("drawing_task_capacity", "当前视图的绘图任务记录已达上限，请新建图表视图。")
            context = read_chart_context(context_ref, candle_scope="loaded", limit=4000)
            if context["symbol"].casefold() != symbol.strip().casefold():
                raise LineError("drawing_task_symbol_changed", "当前标的与绘图要求不一致，请先打开目标图。")
            binding = {"context_ref": context_ref, "expected_revision": context["revision"],
                       "chart_session": context["source_chart_session"], "symbol": context["symbol"]}
            record = {"intent": intent, "items": []}
            chart_service._atomic_runtime_json(path, record)
            edits = []
            for request in requests:
                function, parameters, kind = analysis_for(request)
                result = run_function(**binding, function=function, parameters=parameters)
                summary = result["summary"]
                children = request_edits(request, result, kind)
                item = {"tool": request.tool, "status": "selected" if children else "no_candidate", "object_count": len(children)}
                if request.tool == "abc" and children:
                    selected = summary["candidates"][request.candidate_number - 1]
                    item["interpretation"] = selected.get("interpretation", {"selection_source": "automatic_geometry_rule", "elliott_wave_validated": False, "wave_completion": "not_determined"})
                record["items"].append(item)
                if not children:
                    item["diagnostic"] = candidate_diagnostic(request, summary)
                    if summary.get("limitations"):
                        item["limitations"] = summary["limitations"]
                edits.extend(children)
            if not edits:
                record["result"] = {"ok": True, "status": "no_candidate", "items": record["items"], "chart_modified": False}
                chart_service._atomic_runtime_json(path, record)
                return record["result"]
            prepared = prepare_chart_edit(**binding, request_id="multi:" + request_id,
                                          edit=ChartEdit(kind="drawing_batch", action="create", edits=edits))
            record["candidate"] = prepared["chart_session"]
            offset = 0
            for item in record["items"]:
                count = item["object_count"]
                if count:
                    objects = prepared["object"]["objects"][offset:offset + count]
                    ids = [obj.get("id") for obj in objects]
                    warnings = [{**w, "object_id": obj["id"]} for obj in objects for w in obj.get("warnings", [])]
                    if warnings:
                        item["warnings"] = warnings
                    item.update(object_id=ids[0], object_ids=ids)
                    offset += count
            chart_service._atomic_runtime_json(path, record)
        candidate = record["candidate"]
        # request_apply is itself single-delivery and safe after a lost response.
        try:
            status = request_chart_apply(context_ref, candidate)
        except LineError as exc:
            receipt = getattr(exc, "receipt", {})
            if receipt.get("apply_status") in {"not_requested", "outcome_unknown"}:
                unsent = receipt["apply_status"] == "not_requested"
                outcome = "not_applied" if unsent else "outcome_unknown"
                items = [{**item, "status": outcome} if item["status"] == "selected" else item for item in record["items"]]
                record["result"] = {"ok": False, "error": exc.code, "status": outcome, "message": str(exc),
                                    "chart_modified": False if unsent else None, "items": items, **receipt}
                chart_service._atomic_runtime_json(path, record)
                return record["result"]
            raise
        status = await wait_for_chart_receipt(context_ref, candidate, status, wait_ms)
        result = {"ok": True, "status": status["apply_status"], "context_ref": context_ref,
                  "candidate_chart_session": candidate, "history_session": status.get("history_session"), "items": record["items"],
                  "chart_modified": status["apply_status"] == "applied", "render_verified": False,
                  "ui_receipt": status.get("ui_receipt"),
                  "drawing_feedback": status.get("drawing_feedback")}
        if status["apply_status"] in {"delivered", "outcome_unknown"}:
            result.update(chart_modified=None, message="图表是否已修改尚未确认。请核对原操作，不要重发。",
                          next_action="check_original_candidate_status_do_not_resend")
        for item in result["items"]:
            if item["status"] != "no_candidate":
                item["status"] = status["apply_status"]
        if status["apply_status"] not in {"queued", "delivered"}:
            record["result"] = result
        chart_service._atomic_runtime_json(path, record)
        if result.get("chart_modified") is True:
            record_usage("draw")
        return result
    finally:
        lock.unlink()

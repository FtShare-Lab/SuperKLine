"""Versioned deterministic functions on an explicitly aligned live-chart snapshot.

Results are host/view scoped, immutable, bounded, and never apply a drawing.
"""
from __future__ import annotations
from tools.nine_count import compact_nine_count

from copy import deepcopy
import hashlib
import json
import re
from time import perf_counter

from pydantic import ValidationError

import chart_service
from core.adjustment import normalize_adjustment
from tools.chart_context import read_chart_context
from tools.lines import LineError
from tools.automatic_analysis import candidate_function_for_kind, candidate_edit_parameters
from tools.chart_math import (
    ChartFunctionParameters, FunctionName, FUNCTIONS, _calculate, _version, list_functions,
)


def _hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _data_identity(context):
    return {key: context.get(key) for key in ("symbol", "interval", "interval_value", "data_provenance")} | {
        "adjust": normalize_adjustment(context.get("adjust")), "candles": context["candles"]}


def _binding(context):
    return {"host_process_id": chart_service.HOST_PROCESS_ID,
            **{k: context[k] for k in ("context_ref", "conversation_id", "view_id")},
            "data_fingerprint": _hash(_data_identity(context))}


def _directory(context):
    return chart_service.RUNTIME_DIR / "functions" / str(chart_service.HOST_PROCESS_ID) / context["context_ref"]


def run_function(context_ref, expected_revision, chart_session, symbol, function, parameters):
    from tools.chart_edits import require_alignment
    started = perf_counter()
    # MCP validates this model before dispatch, but the browser workbench sends
    # JSON directly through the local chart service. Both entrances must use
    # the same parameter contract before any calculation or result is stored.
    if not isinstance(parameters, ChartFunctionParameters):
        try:
            parameters = ChartFunctionParameters.model_validate(parameters)
        except ValidationError:
            raise LineError("invalid_function_parameters", "绘图函数参数无效，请核对函数目录中的参数类型与范围。") from None
    context = read_chart_context(context_ref, candle_scope="loaded", limit=4000)
    if type(expected_revision) is not int or context["revision"] != expected_revision:
        raise LineError("chart_context_revision_conflict", "当前观察版本已改变，请重新读取当前图。")
    payload = chart_service.read_chart_snapshot(chart_session)
    if payload is None: raise LineError("chart_session_not_found", "当前命名来源不存在。")
    require_alignment(context, payload, chart_session, symbol)
    calculation = _calculate(payload, function, parameters, candles=context["candles"], context=context)
    record = {"schema_version": 1, "binding": _binding(context), **calculation}
    if len(json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()) > (262144 if function in {"price_series_line", "price_band", "price_sticks", "price_pattern_candidates", "nine_count"} else 32768):
        raise LineError("chart_function_result_too_large", "函数结果超出本阶段容量限制，未保存或绘图。")
    result_ref = _hash(record)
    refreshed = read_chart_context(context_ref, candle_scope="loaded", limit=4000)
    if refreshed["revision"] != expected_revision or _binding(refreshed) != record["binding"]:
        raise LineError("chart_context_revision_conflict", "计算期间当前图已变化，未保存结果。")
    directory = _directory(context)
    path = directory / (result_ref + ".json")
    if not path.exists():
        if directory.exists() and sum(1 for _ in directory.glob("*.json")) >= 64:
            raise LineError("chart_function_capacity", "当前图表已保存 64 个结果。可复用本图当前版本的已有引用，或新建独立图表继续计算。旧引用不会自动删除。")
        chart_service._atomic_runtime_json(path, record)
    else:
        try:
            if json.loads(path.read_text(encoding="utf-8")) != record: raise ValueError("conflict")
        except (OSError, ValueError):
            raise LineError("chart_function_result_invalid", "已保存结果无效，未覆盖旧引用。") from None
    return {"ok": True, "result_ref": result_ref, "function": function,
            "function_version": calculation["function_version"],
            "result_usage": calculation["result_usage"],
            "kind": calculation["kind"], "parameters": calculation["parameters"], "summary": (
                compact_nine_count(calculation["summary"])
                if function == "nine_count" else calculation["summary"]),
            "data_fingerprint": record["binding"]["data_fingerprint"],
            "data_scope": {k: context.get(k) for k in ("symbol", "interval", "interval_value", "adjust", "loaded_range")},
            "calculation_ms": round((perf_counter() - started) * 1000, 3),
            "chart_modified": False, "render_verified": False, "pattern_quality_verified": False}


def _read_result_record(result_ref, context, kind):
    if not isinstance(result_ref, str) or not re.fullmatch(r"[a-f0-9]{64}", result_ref):
        raise LineError("invalid_function_result_ref", "请使用 run_chart_function 返回的完整结果引用。")
    path = _directory(context) / (result_ref + ".json")
    try:
        if path.stat().st_size > 262144: raise ValueError("size")
        record = json.loads(path.read_text(encoding="utf-8"))
        if _hash(record) != result_ref or record["schema_version"] != 1: raise ValueError("hash")
        if record.get("function") not in {"price_series_line", "price_band", "price_sticks", "price_pattern_candidates", "nine_count"} and path.stat().st_size > 32768: raise ValueError("size")
    except (OSError, ValueError, TypeError, KeyError):
        raise LineError("chart_function_result_unavailable", "结果引用不存在或已失效；不能借用其他视图或宿主的结果。") from None
    if (record["binding"] != _binding(context) or record.get("function_version") != _version(record.get("function"))
        or record.get("function") not in FUNCTIONS or record.get("kind") != kind):
        raise LineError("chart_function_result_mismatch", "结果的行情、归属、版本或图形类型已不匹配，请重新计算。")
    return record


def resolve_result(result_ref, context, kind):
    record = _read_result_record(result_ref, context, "nine_count" if kind == "nine_count" else kind)
    if kind == "nine_count" and record.get("function") == "nine_count":
        return {"marks": deepcopy(record["summary"]["marks"]), "events": deepcopy(record["summary"]["events"]),
                "as_of": record["summary"]["as_of"], "rule_version": record["summary"]["rule_version"]}
    if record.get("result_usage") != "guarded_drawing":
        raise LineError("chart_function_result_not_drawable", "该函数结果仅供分析，不能作为绘图几何引用。")
    if kind == "series_line":
        if not isinstance(record.get("render_values"), list) or not any(v is not None for v in record["render_values"]):
            raise LineError("empty_price_series", "条件没有命中可绘制K线，未创建空图形。")
        return {"source": deepcopy(record["parameters"]["value_source"]),
                "condition": deepcopy(record["parameters"]["condition"]),
                "values": deepcopy(record["render_values"])}
    if record["function"] == "conditional_annotation":
        if not isinstance(record.get("drawing_parameters"), dict):
            raise LineError("no_conditional_match", "条件未命中已加载K线，未创建标注。")
        return deepcopy(record["drawing_parameters"])
    if kind == "price_band":
        upper, lower = record.get("render_upper_values"), record.get("render_lower_values")
        if not isinstance(upper, list) or not isinstance(lower, list) or not any(v is not None for v in upper):
            raise LineError("empty_price_band", "条件没有命中可填充K线，未创建空带。")
        return {"upper_source": deepcopy(record["parameters"]["upper_source"]),
                "lower_source": deepcopy(record["parameters"]["lower_source"]),
                "condition": deepcopy(record["parameters"]["condition"]),
                "upper_values": deepcopy(upper), "lower_values": deepcopy(lower)}
    if kind == "price_sticks":
        start, end = record.get("render_start_values"), record.get("render_end_values")
        if not isinstance(start, list) or not isinstance(end, list) or not any(v is not None for v in start):
            raise LineError("empty_price_sticks", "条件没有命中可绘制柱线，未创建空对象。")
        return {"start_source": deepcopy(record["parameters"]["start_source"]),
                "end_source": deepcopy(record["parameters"]["end_source"]),
                "condition": deepcopy(record["parameters"]["condition"]),
                "start_values": deepcopy(start), "end_values": deepcopy(end)}
    return deepcopy(record["parameters"])


def resolve_selected_candidate(result_ref, context, kind, number):
    """Resolve one reviewed 1-based candidate; never alters a chart by itself."""
    function = candidate_function_for_kind(kind)
    record = _read_result_record(result_ref, context, function)
    if record.get("result_usage") != "analysis_only":
        raise LineError("candidate_result_not_analysis", "该引用不是只读候选结果。")
    return candidate_edit_parameters(kind, record.get("summary", {}), number)

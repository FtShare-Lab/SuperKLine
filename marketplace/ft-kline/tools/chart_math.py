"""Host-independent chart function catalog, validation and calculations."""
from __future__ import annotations

from copy import deepcopy
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from tools.channels import CHANNEL_COMMAND, edit_channel
from tools.fibonacci import DEFAULT_RATIOS, FIBONACCI_COMMAND, edit_fibonacci
from tools.lines import LineError
from tools.rectangles import RECTANGLE_COMMAND, edit_rectangle
from tools.polylines import LabeledPoint, POLYLINE_COMMAND, edit_polyline
from tools.pivots import confirmed_pivots
from tools.automatic_analysis import AUTOMATIC_ANALYSES, analyze_automatic
from tools.regression_channels import regression_channel
from tools.price_series import PriceCondition, PriceSource, SERIES_COMMAND, calculate_price_series, edit_price_series
from tools.annotations import edit_annotation, _validate_content
from tools.price_bands import BAND_COMMAND, calculate_price_band, edit_price_band
from tools.price_sticks import STICKS_COMMAND, calculate_price_sticks, edit_price_sticks
from tools.trend_lines import resolve_anchor_time

FunctionName = Literal["fibonacci_retracement", "parallel_channel", "range_box", "labeled_polyline", "pivot_candidates", "recent_drawing_candidates", "regression_channel", "channel_candidates", "range_candidates", "price_pattern_candidates", "nine_count", "price_series_line", "conditional_annotation", "price_band", "price_sticks"]
VERSION = "1"
ANALYSIS_ONLY = {"pivot_candidates", "regression_channel"} | AUTOMATIC_ANALYSES.keys()


def _version(function):
    return AUTOMATIC_ANALYSES[function].version if function in AUTOMATIC_ANALYSES else VERSION


FUNCTIONS = {
    "fibonacci_retracement": ("fibonacci_retracement", edit_fibonacci,
        ("start_time", "start_price", "end_time", "end_price"), ("ratios",)),
    "parallel_channel": ("channel", edit_channel,
        ("start_time", "start_price", "end_time", "end_price", "parallel_time", "parallel_price"), ()),
    "range_box": ("rectangle", edit_rectangle,
        ("start_time", "end_time", "lower_price", "upper_price"), ()),
    "labeled_polyline": ("labeled_polyline", edit_polyline, ("points",), ()),
    "pivot_candidates": ("pivot_candidates", None, (), ("left_bars", "right_bars", "mode", "limit")),
    "recent_drawing_candidates": ("recent_drawing_candidates", None,
        AUTOMATIC_ANALYSES["recent_drawing_candidates"].required, AUTOMATIC_ANALYSES["recent_drawing_candidates"].optional),
    "regression_channel": ("regression_channel", None, ("start_time", "end_time"), ("multiplier",)),
    **{name: (name, None, spec.required, spec.optional) for name, spec in AUTOMATIC_ANALYSES.items()
       if name != "recent_drawing_candidates"},
    "price_series_line": ("series_line", edit_price_series, ("value_source",), ("condition",)),
    "conditional_annotation": ("annotation_kind_parameter", edit_annotation,
        ("annotation_kind", "anchor_source", "condition"), ("annotation_text", "annotation_value", "annotation_icon")),
    "price_band": ("price_band", edit_price_band, ("upper_source", "lower_source"), ("condition",)),
    "price_sticks": ("price_sticks", edit_price_sticks, ("start_source", "end_source"), ("condition",)),
}


class ChartFunctionParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_time: str | None = None
    end_time: str | None = None
    start_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    end_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    parallel_time: str | None = None
    parallel_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    lower_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    upper_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    ratios: list[Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]] | None = Field(default=None, min_length=1, max_length=16)
    price_scale: Literal["linear"] = "linear"
    points: list[LabeledPoint] | None = Field(default=None, min_length=2, max_length=8,
                                           description="时间递增、组内标签唯一的2至8个明确锚点；不是自动识浪")
    left_bars: int | None = Field(default=None, strict=True, ge=1, le=20, description="左侧比较K线数；默认2")
    right_bars: int | None = Field(default=None, strict=True, ge=1, le=20, description="右侧确认K线数；默认2")
    mode: Literal["high", "low", "both"] | None = Field(default=None, description="返回局部高点、低点或两者；默认both")
    drawing_type: Literal["horizontal", "trend", "fibonacci", "abc"] | None = None
    closed_daily_only: bool | None = Field(default=None, strict=True,
                                          description="只使用可确认收盘的 A／港／美股单日线")
    limit: int | None = Field(default=None, strict=True, ge=1, le=50, description="最多返回最新候选数；默认20")
    multiplier: float | None = Field(default=None, strict=True, ge=0.5, le=5, allow_inf_nan=False,
                                     description="回归上下轨距离倍数；默认2，乘以回归残差总体RMS")
    direction: Literal["ascending", "descending", "both"] | None = Field(default=None, description="通道候选方向；默认both")
    scope: Literal["current", "historical"] | None = Field(default=None, description="通道候选范围；默认current，仅历史回看时选historical")
    lookback_bars: int | None = Field(default=None, strict=True, ge=30, le=300, description="最近已加载K线根数；默认120")
    min_span_bars: int | None = Field(default=None, strict=True, ge=10, le=100, description="两基准锚点最小间隔；默认12")
    max_candidates: int | None = Field(default=None, strict=True, ge=1, le=5, description="最多返回候选数；默认3")
    window_sizes: list[Annotated[int, Field(strict=True, ge=16, le=120)]] | None = Field(
        default=None, min_length=1, max_length=8, description="平台候选窗口根数；默认20、30、40、60；不得重复")
    pattern_types: list[Literal["double_top", "double_bottom", "head_shoulders_top", "head_shoulders_bottom", "platform"]] | None = Field(default=None, min_length=1, max_length=5)
    anchor_times: list[int] | None = Field(default=None, min_length=3, max_length=5,
                                           description="用户按时间顺序指定的形态锚点，仍须通过标准规则验证")
    display_bars: int | None = Field(default=None, strict=True, ge=30, le=240)
    value_source: PriceSource | None = Field(default=None, description="序列线取值：OHLC、SMA 或 EMA(close, 2至200根)")
    condition: PriceCondition | None = Field(default=None, description="可选价格条件；不接受宿主传入行情数组或代码")
    anchor_source: PriceSource | None = Field(default=None, description="条件标注所用价格锚点，取最新一根满足条件的已加载K线")
    annotation_kind: Literal["text_annotation", "number_annotation", "icon_annotation"] | None = None
    annotation_text: str | None = Field(default=None, min_length=1, max_length=120)
    annotation_value: float | None = Field(default=None, strict=True, allow_inf_nan=False)
    annotation_icon: Literal["arrow_up", "arrow_down", "diamond"] | None = None
    upper_source: PriceSource | None = Field(default=None, description="带状填充上边界价格来源")
    lower_source: PriceSource | None = Field(default=None, description="带状填充下边界价格来源")
    start_source: PriceSource | None = Field(default=None, description="逐K线柱线起点价格来源")
    end_source: PriceSource | None = Field(default=None, description="逐K线柱线终点价格来源")


def list_functions():
    schema = ChartFunctionParameters.model_json_schema()
    properties = schema["properties"]
    return {"schema_version": 1, "functions": [
        {"name": name, "version": _version(name), "drawing_kind": None if name in ANALYSIS_ONLY else kind, "required_parameters": list(required),
         "result_usage": "analysis_only" if name in ANALYSIS_ONLY else "guarded_drawing",
         "optional_parameters": list(optional) + ([] if name in ANALYSIS_ONLY else ["price_scale"]),
         "defaults": ({"left_bars": 2, "right_bars": 2, "mode": "both", "limit": 20}
                      if name == "pivot_candidates" else
                      deepcopy(AUTOMATIC_ANALYSES[name].defaults) if name in AUTOMATIC_ANALYSES else
                      {"multiplier": 2.0} if name == "regression_channel" else
                      {"condition": None, "price_scale": "linear"} if name == "price_series_line" else
                      {"selection": "latest_match", "price_scale": "linear"} if name == "conditional_annotation" else
                      {"condition": None, "price_scale": "linear"} if name in {"price_band", "price_sticks"} else
                      {"price_scale": "linear", **({"ratios": list(DEFAULT_RATIOS)} if name == "fibonacci_retracement" else {})}),
         "limits": {"loaded_bars": 4000, "automatic_anchor_selection": False,
                    "price_scale": "linear", "time": "exact_loaded_bar", "applies_chart": False,
                    **({"closed_daily_only": True, "recent_confirmed_pivots": True,
                        "automatic_anchor_selection": "candidates_only_not_drawing",
                        "candidate_limit": [1, 5], "applies_chart": False,
                        "direct_request_may_select_latest": True} if name == "recent_drawing_candidates" else
                       {"window_bars": [1, 20], "candidate_limit": [1, 50],
                        "rule": "strict_local_extremum", "ties": "equal_neighbor_is_not_a_pivot",
                        "requires_complete_right_window": True} if name == "pivot_candidates" else
                       {"minimum_range_bars": 10, "maximum_range_bars": 4000,
                        "price_source": "close", "x_axis": "loaded_candle_index",
                        "boundary_rule": "ols_close_plus_minus_multiplier_times_population_rms_residual",
                        "automatic_anchor_selection": False} if name == "regression_channel" else
                       {"lookback_bars": [30, 300], "pivot_window_bars": [1, 20],
                        "minimum_anchor_span_bars": [10, 100], "candidate_limit": [1, 5],
                        "anchor_rule": "two_confirmed_same_side_pivots_plus_widest_interior_opposite_pivot",
                        "automatic_anchor_selection": "candidates_only_not_drawing",
                        "current_end_age_bars": 8, "max_width_fraction_of_median_close": 0.12,
                        "max_width_to_base_move": 2.0,
                        "max_outside_bar_fraction": 0.20,
                        "same_family_slope_tolerance": 0.10,
                        "same_family_width_tolerance": 0.10,
                        "current_post_end_check": "arithmetic_extension_to_latest_not_breakout_confirmation",
                        "requires_result_review": True, "direct_request_may_select_latest": True} if name == "channel_candidates" else
                       {"window_size_bars": [16, 120], "candidate_limit": [1, 5],
                        "end_policy": "latest_loaded_bar_only",
                        "boundary_rule": "full_window_max_high_min_low",
                        "requires_separated_touches_on_both_edges": True,
                        "checks_full_and_recent_close_drift": True,
                        "automatic_anchor_selection": "candidates_only_not_drawing",
                        "requires_result_review": True, "direct_request_may_select_latest": True} if name == "range_candidates" else
                       {"market": ["CN", "HK", "US"], "interval": "single_daily_only",
                        "lookback_bars": [60, 300], "candidate_limit": [1, 5],
                        "pivot_window": [2, 2], "atr_period": 14, "breakout_buffer_atr": 0.25,
                        "confirmation": "two_consecutive_closed_daily_closes",
                        "requires_result_review": True, "direct_request_may_select_latest": True} if name == "price_pattern_candidates" else
                       {"market": ["CN", "HK", "US"], "interval": "single_daily_only",
                        "display_bars": [30, 240], "comparison_lag": 4,
                        "completed_count": 9, "repeat_while_same_direction": False,
                        "requires_result_review": True, "direct_request_may_apply": True} if name == "nine_count" else
                       {"maximum_series_objects": 8, "value_sources": ["open", "high", "low", "close", "sma_close", "ema_close"],
                        "sma_period": [2, 200], "ema_period": [2, 200], "conditions": ["gt", "gte", "lt", "lte"],
                        "zero_matches": "do_not_draw", "pane": "candle"} if name == "price_series_line" else
                       {"selection": "latest_matched_loaded_bar_only", "maximum_annotations": 80,
                        "value_sources": ["open", "high", "low", "close", "sma_close", "ema_close"],
                        "conditions": ["gt", "gte", "lt", "lte"], "zero_matches": "do_not_draw",
                        "content_rule": "exactly_one_matching_annotation_text_value_or_icon"}
                        if name == "conditional_annotation" else
                       {"maximum_band_objects": 4, "boundary_rule": "upper_strictly_above_lower_on_every_matched_bar",
                        "zero_matches": "do_not_draw", "pane": "candle", "conditions": ["gt", "gte", "lt", "lte"]}
                        if name == "price_band" else
                       {"maximum_stick_objects": 4, "zero_length": "omitted", "pane": "candle",
                        "value_sources": ["open", "high", "low", "close", "sma_close", "ema_close"],
                        "conditions": ["gt", "gte", "lt", "lte"]} if name == "price_sticks" else {})},
         "parameter_schema": {"type": "object", "additionalProperties": False, "required": list(required),
                              "properties": {key: properties[key] for key in
                                             (*required, *optional, *(() if name in ANALYSIS_ONLY else ("price_scale",)))},
                              **({"$defs": schema["$defs"]} if name in {"labeled_polyline", "price_series_line", "conditional_annotation", "price_band", "price_sticks"} else {})}}
        for name, (kind, _, required, optional) in FUNCTIONS.items()],
        "workflow": "get_chart_context -> run_chart_function -> prepare_chart_edit(result_ref) -> apply_chart_edit -> get_chart_edit_status",
        "analysis_only_workflow": "get_chart_context -> run_chart_function; inspect analysis. A direct drawing request authorizes the first suitable candidate without another confirmation; analysis-only or proposal-first requests do not. All automatic candidates use candidate_result_ref, candidate_number and user_confirmed_candidate=true after selection. Nine-count marks use a current result_ref. Both then use prepare/apply/status; historical anchors do not prove a current breakout",
        "pattern_quality_verified": False}


def _calculate(payload, function, parameters, *, candles=None, context=None):
    if function not in FUNCTIONS:
        raise LineError("unknown_chart_function", "未知函数，请查询 list_chart_functions；不执行任意公式或代码。")
    kind, editor, required, optional = FUNCTIONS[function]
    values = parameters.model_dump(exclude_none=True)
    values.pop("price_scale")
    if values.keys() - set(required + optional):
        unexpected = sorted(values.keys() - set(required + optional))
        raise LineError("invalid_function_parameters",
                        f"{function} 不支持参数：{', '.join(unexpected)}；合法参数：{', '.join(required + optional)}。")
    if any(k not in values for k in required):
        raise LineError("missing_anchor", "缺少明确锚点或边界；请向用户澄清，不自动选择。")
    if function in AUTOMATIC_ANALYSES:
        if not isinstance(context, dict):
            raise LineError("daily_analysis_unavailable", "当前图缺少可核对的已加载日线。")
        result, normalized = analyze_automatic(function, candles, symbol=context.get("symbol"),
            interval=context.get("interval"), source_interval=context.get("source_interval"),
            interval_value=context.get("interval_value"),
            provider=context.get("data_provenance", {}).get("provider"),
            volume_unit=context.get("display_volume_unit"), parameters=values)
        return {"function": function, "function_version": _version(function), "kind": kind,
                "result_usage": "analysis_only", "parameters": normalized, "price_scale": "linear", "summary": result}
    if function == "pivot_candidates":
        rows = candles
        if not isinstance(rows, list):
            raise LineError("pivot_data_unavailable", "当前图没有可读取的已加载K线，未补取行情。")
        result = confirmed_pivots(rows, left_bars=values.get("left_bars", 2),
                                  right_bars=values.get("right_bars", 2), mode=values.get("mode", "both"),
                                  limit=values.get("limit", 20))
        normalized = {"left_bars": result["left_bars"], "right_bars": result["right_bars"],
                      "mode": result["mode"], "limit": result["limit"]}
        return {"function": function, "function_version": VERSION, "kind": kind,
                "result_usage": "analysis_only", "parameters": normalized, "price_scale": "linear",
                "summary": {k: deepcopy(v) for k, v in result.items() if k not in normalized}}
    if function == "regression_channel":
        start = resolve_anchor_time(payload, values["start_time"])
        end = resolve_anchor_time(payload, values["end_time"])
        result = regression_channel(candles, start_time=start, end_time=end,
                                    multiplier=values.get("multiplier", 2.0))
        normalized = {"start_time": str(start), "end_time": str(end), "multiplier": result["multiplier"]}
        return {"function": function, "function_version": VERSION, "kind": kind,
                "result_usage": "analysis_only", "parameters": normalized, "price_scale": "linear",
                "summary": result}
    if function == "price_series_line":
        if not isinstance(candles, list) or values.get("value_source") is None:
            raise LineError("price_series_data_unavailable", "当前图没有可读取的已加载K线，未补取行情。")
        source = PriceSource.model_validate(values["value_source"])
        condition = PriceCondition.model_validate(values["condition"]) if values.get("condition") is not None else None
        calculation = calculate_price_series(candles, source, condition)
        return {"function": function, "function_version": _version(function), "kind": kind,
                "result_usage": "guarded_drawing", "parameters": {"value_source": source.model_dump(exclude_none=True),
                    "condition": condition.model_dump(exclude_none=True) if condition else None},
                "price_scale": "linear", "summary": calculation["summary"],
                "render_values": calculation["values"]}
    if function == "conditional_annotation":
        annotation_kind = values["annotation_kind"]
        source = PriceSource.model_validate(values["anchor_source"])
        condition = PriceCondition.model_validate(values["condition"])
        content_key = {"text_annotation": "annotation_text", "number_annotation": "annotation_value",
                       "icon_annotation": "annotation_icon"}[annotation_kind]
        if content_key not in values or set(values) & {"annotation_text", "annotation_value", "annotation_icon"} != {content_key}:
            raise LineError("invalid_conditional_annotation_content", "请只填写对应标注类型的一项文字、数值或图标内容。")
        content_text, content_value = _validate_content(annotation_kind, values.get("annotation_text"),
                                                         values.get("annotation_value"), values.get("annotation_icon"))
        if annotation_kind == "text_annotation": values[content_key] = content_text
        elif annotation_kind == "number_annotation": values[content_key] = content_value
        calculation = calculate_price_series(candles, source, condition)
        matches = [index for index, value in enumerate(calculation["values"]) if value is not None]
        drawing_parameters = None
        if matches:
            index = matches[-1]
            drawing_parameters = {"anchor_time": str(candles[index]["time"]),
                                  "anchor_price": calculation["values"][index], content_key: values[content_key]}
            # Reuse the existing annotation editor for content and exact-bar validation.
            editor_arguments = {"kind": annotation_kind, "anchor_time": drawing_parameters["anchor_time"],
                                "anchor_price": drawing_parameters["anchor_price"],
                                {"annotation_text": "text", "annotation_value": "value",
                                 "annotation_icon": "icon"}[content_key]: values[content_key]}
            _, annotation = edit_annotation(payload, "create", **editor_arguments)
            drawing_parameters["anchor_price"] = annotation["price"]
        return {"function": function, "function_version": VERSION, "kind": annotation_kind,
                "result_usage": "guarded_drawing", "parameters": {"annotation_kind": annotation_kind,
                    "anchor_source": source.model_dump(exclude_none=True),
                    "condition": condition.model_dump(exclude_none=True), content_key: values[content_key]},
                "drawing_parameters": drawing_parameters, "price_scale": "linear",
                "summary": {**calculation["summary"], "selection_rule": "latest_matched_loaded_bar_only",
                    "selected_time": drawing_parameters["anchor_time"] if drawing_parameters else None,
                    "selected_price": drawing_parameters["anchor_price"] if drawing_parameters else None,
                    "bars_ago": len(candles) - 1 - matches[-1] if matches else None}}
    if function == "price_band":
        upper_source = PriceSource.model_validate(values["upper_source"])
        lower_source = PriceSource.model_validate(values["lower_source"])
        condition = PriceCondition.model_validate(values["condition"]) if values.get("condition") is not None else None
        calculated = calculate_price_band(candles, upper_source, lower_source, condition)
        return {"function": function, "function_version": VERSION, "kind": kind,
                "result_usage": "guarded_drawing", "parameters": {
                    "upper_source": upper_source.model_dump(exclude_none=True),
                    "lower_source": lower_source.model_dump(exclude_none=True),
                    "condition": condition.model_dump(exclude_none=True) if condition else None},
                "price_scale": "linear", "summary": calculated["summary"],
                "render_upper_values": calculated["upper_values"],
                "render_lower_values": calculated["lower_values"]}
    if function == "price_sticks":
        start_source = PriceSource.model_validate(values["start_source"])
        end_source = PriceSource.model_validate(values["end_source"])
        condition = PriceCondition.model_validate(values["condition"]) if values.get("condition") is not None else None
        calculated = calculate_price_sticks(candles, start_source, end_source, condition)
        return {"function": function, "function_version": VERSION, "kind": kind,
                "result_usage": "guarded_drawing", "parameters": {
                    "start_source": start_source.model_dump(exclude_none=True),
                    "end_source": end_source.model_dump(exclude_none=True),
                    "condition": condition.model_dump(exclude_none=True) if condition else None},
                "price_scale": "linear", "summary": calculated["summary"],
                "render_start_values": calculated["start_values"],
                "render_end_values": calculated["end_values"]}
    # Editors already implement all geometry/anchor validation. Work only on a
    # temporary copy; never publish their temporary IDs or duplicate the math.
    command = {"channel": CHANNEL_COMMAND, "rectangle": RECTANGLE_COMMAND, "fibonacci_retracement": FIBONACCI_COMMAND,
               "labeled_polyline": POLYLINE_COMMAND}[kind]
    calculation_input = {**payload, "chartCommands": [c for c in payload["chartCommands"] if c.get("type") != command]}
    _, obj = editor(calculation_input, "create", **values)
    normalized = {}
    if kind == "labeled_polyline":
        normalized = {"points": [{**p, "time": str(p["time"])} for p in obj["points"]]}
        from core.drawing_interpretation import polyline_interpretation
        summary = {"points": deepcopy(obj["points"]), "point_count": len(obj["points"]), "automatic_wave_recognition": False,
                   "interpretation": polyline_interpretation(obj["points"])}
    elif kind == "rectangle":
        normalized = {k: str(obj[k]) if k.endswith("_time") else obj[k] for k in required}
        summary = {k: obj[k] for k in required}
    else:
        for prefix, key in (("start", "from"), ("end", "to"), ("parallel", "parallel")):
            if key in obj:
                normalized.update({prefix + "_time": str(obj[key]["time"]), prefix + "_price": obj[key]["price"]})
        summary = {k: deepcopy(obj[k]) for k in ("from", "to", "parallel", "levels", "upper", "lower", "width", "direction") if k in obj}
        if kind == "fibonacci_retracement": normalized["ratios"] = obj["ratios"]
    return {"function": function, "function_version": VERSION, "kind": kind,
            "result_usage": "guarded_drawing",
            "parameters": normalized, "price_scale": "linear", "summary": summary}

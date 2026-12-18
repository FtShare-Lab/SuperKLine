"""Common named drawing requests and analysis mapping for both hosts."""
from typing import Annotated, Any, Literal
from tools.lines import LineError
from pydantic import BaseModel, ConfigDict, Field, model_validator

# Keep the wire schema useful for agents while the host edit model validates
# each full child (including all kind-specific parameters) during preparation.
BatchChild = Annotated[dict[str, Any], Field(json_schema_extra={
    "required": ["kind", "action"], "properties": {
        "kind": {"type": "string"}, "action": {"enum": ["create", "update", "delete"]},
        "object_id": {"type": "string", "minLength": 1, "maxLength": 128,
                      "description": "Stable ID from the current chart. Required for update and delete. Never deletes by kind."},
        "result_ref": {"type": "string", "pattern": "^[a-f0-9]{64}$",
                       "description": "The bound chart function result for this child."}}})]


def require_editable_target(drawings, object_id, kind):
    matches = [obj for obj in drawings if obj.get("id") == object_id]
    if not matches:
        raise LineError("id_not_found", f"当前图形清单中找不到 ID {object_id!r}。请重新读取对象清单。")
    if len(matches) != 1:
        raise LineError("ambiguous_drawing_id", f"当前图形清单中 ID {object_id!r} 不唯一。")
    target = matches[0]
    if target.get("origin") != "ai":
        raise LineError("drawing_not_editable", f"ID {object_id!r} 对应的图形不可由 AI 修改或删除。")
    if target["kind"] != kind:
        raise LineError("drawing_kind_mismatch", f"ID {object_id!r} 的类型是 {target['kind']}，请求的类型是 {kind}。")
    return target


def validate_batch(edit, fields):
    if edit.object_id is not None or set(fields) != {"edits"} or edit.action not in {"create", "delete"}:
        raise LineError("invalid_drawing_transaction", "批次只填 kind、action、edits。混合操作用 create，定向删除可用 delete。")
    if edit.action == "delete" and any(
        child.get("action") != "delete" or set(child) != {"kind", "action", "object_id"}
        or not isinstance(child["object_id"], str) or not child["object_id"].strip()
        or child["kind"] in ("all_drawings", "drawing_history", "drawing_batch")
        for child in edit.edits
    ):
        raise LineError("invalid_drawing_transaction", "批量删除的每项只填具体图形 kind、action=delete 和当前图的 object_id。")


class DrawingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Literal["horizontal", "trend", "fibonacci", "abc", "channel", "rectangle",
                  "double_top", "double_bottom", "head_shoulders_top", "head_shoulders_bottom", "platform", "nine_count", "box_levels"]
    direction: Literal["ascending", "descending", "both"] = "both"
    extend_to_latest: bool | None = Field(default=None, strict=True, description="Channel display only. Project to the latest loaded candle.")
    lookback_bars: int = Field(default=240, strict=True, ge=60, le=300)
    candidate_number: int = Field(default=1, strict=True, ge=1, le=5)
    name: str | None = Field(default=None, max_length=48)
    color: Literal["info", "warning", "danger", "success"] | None = None
    lower_color: Literal["info", "warning", "danger", "success"] | None = None
    upper_color: Literal["info", "warning", "danger", "success"] | None = None
    lower_name: str | None = Field(default=None, max_length=48)
    upper_name: str | None = Field(default=None, max_length=48)

    @model_validator(mode="after")
    def validate_boundary_styles(self):
        if self.tool != "channel" and self.extend_to_latest is not None:
            raise ValueError("只有通道支持延伸到最新 K 线。")
        if self.tool != "box_levels" and any(getattr(self, field) is not None for field in ("lower_color", "upper_color", "lower_name", "upper_name")):
            raise ValueError("边界样式仅适用于 box_levels。")
        return self


def analysis_for(request):
    tool = request.tool
    if tool in {"horizontal", "trend", "fibonacci", "abc"}:
        return "recent_drawing_candidates", {"drawing_type": tool, "lookback_bars": request.lookback_bars, "max_candidates": 5}, {
            "horizontal": "horizontal_line", "trend": "trend_line", "fibonacci": "fibonacci_retracement", "abc": "labeled_polyline"}[tool]
    if tool == "channel":
        return "channel_candidates", {"direction": request.direction, "lookback_bars": request.lookback_bars,
                                      "closed_daily_only": True, "max_candidates": 5}, "channel"
    if tool in {"rectangle", "box_levels"}:
        return "range_candidates", {"closed_daily_only": True, "max_candidates": 5}, "rectangle"
    if tool == "nine_count":
        return "nine_count", {"display_bars": min(request.lookback_bars, 240)}, "nine_count"
    return "price_pattern_candidates", {"pattern_types": [tool], "lookback_bars": request.lookback_bars,
                                        "max_candidates": 5}, "price_pattern"


def request_edits(request, result, kind):
    summary = result["summary"]
    candidates = summary.get("candidates", [])
    if not ((summary.get("returned_marks", 0) > 0 or bool(summary.get("marks"))) if kind == "nine_count" else len(candidates) >= request.candidate_number):
        return []
    edit = {"kind": kind, "action": "create"}
    if kind == "nine_count": edit["result_ref"] = result["result_ref"]
    else: edit.update(candidate_result_ref=result["result_ref"], candidate_number=request.candidate_number, user_confirmed_candidate=True)
    for key in ("name", "color", "extend_to_latest"):
        if getattr(request, key) is not None: edit[key] = getattr(request, key)
    if request.tool != "box_levels": return [edit]
    candidate = candidates[request.candidate_number - 1]
    return [edit, *[{"kind": "horizontal_line", "action": "create", "price": candidate[side + "_price"],
                     "name": getattr(request, side + "_name") if getattr(request, side + "_name") is not None else label,
                     "color": getattr(request, side + "_color") or request.color or "info"}
                    for side, label in (("lower", "下沿 / Lower"), ("upper", "上沿 / Upper"))]]


def candidate_diagnostic(request, summary):
    """Explain a failed selection without turning rejected geometry into an editable result."""
    available = len(summary.get("candidates", []))
    if available and request.candidate_number > available:
        return {"reason": "candidate_number_out_of_range", "message": f"当前只有 {available} 个合格候选，没有第 {request.candidate_number} 个。",
                "available": available}
    near = summary.get("near_miss")
    if near:
        return {"reason": near["blocker"], "message": near["message"], "near_miss": near, "evaluated_bars": summary.get("evaluated_bars")}
    if request.tool == "abc":
        pivots = summary.get("confirmed_pivots", [])
        return {"reason": "insufficient_confirmed_pivots" if len(pivots) < 4 else "no_qualified_abc",
                "confirmed_pivots": pivots, "next_action": "review_confirmed_pivots" if pivots else "review_lookback",
                "review_sequence": summary.get("review_sequence"),
                "message": ((summary.get("review_sequence") or {}).get("message") or
                            ("已确认拐点不足四个。" if len(pivots) < 4 else "未找到符合间距、波幅和回撤规则的四个交替拐点。")),
                "first_blocker": (summary.get("review_sequence") or {}).get("first_blocker"),
                "note": "这些点仅供复核；失败组合不是合格候选。明确选定锚点后可作折线标注，不代表验证了浪型或 C 浪结束。"}
    if request.tool == "channel":
        pairs = summary.get("considered_anchor_pairs", 0)
        counts = summary.get("rejection_counts") or {}
        if pairs and counts.get("wrong_direction") == pairs:
            return {"reason": "wrong_direction", "message": "窗口内所有间隔足够的基准拐点对都不符合所选斜率方向。",
                    "evaluated_bars": summary.get("evaluated_bars"), "considered_anchor_pairs": pairs}
        if pairs and counts.get("no_interior_opposite_pivot") == pairs:
            return {"reason": "no_interior_opposite_pivot", "message": "每对基准锚点之间都缺少能确定平行边界的反向拐点。",
                    "evaluated_bars": summary.get("evaluated_bars"), "considered_anchor_pairs": pairs}
        return {"reason": "no_qualified_triple" if pairs else "no_spaced_base_pair",
                "message": ("当前窗口没有间隔足够的同侧拐点对。" if not pairs else "已检查的组合未通过通道规则，未找到仅有一个可衡量阻断条件的组合。"),
                "evaluated_bars": summary.get("evaluated_bars"), "considered_anchor_pairs": pairs}
    return {"reason": summary.get("no_candidate_reason") or "no_qualified_candidate",
            "message": summary.get("no_candidate_explanation") or "当前窗口未找到符合该工具规则的候选。可换观察窗口，或明确指定锚点。"}

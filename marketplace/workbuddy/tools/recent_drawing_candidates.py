"""Recent, confirmed daily anchors for ordinary drawing tools.

These are geometric suggestions, not wave labels or trading signals. A direct
drawing request permits the host to choose the newest suitable result and
continue through the guarded chart edit; analysis-only requests do not.
"""
from __future__ import annotations

import math

import numpy as np
import talib

from core.drawing_interpretation import polyline_interpretation
from tools.closed_daily import closed_daily
from tools.lines import LineError
from tools.pivots import confirmed_pivots

RULE_VERSION = "recent_drawing_v2"
TYPES = {"horizontal", "trend", "fibonacci", "abc"}


def recent_drawing_candidates(rows, *, symbol: str, provider: str | None,
                              interval: str = "day", source_interval: str | None = "day",
                              interval_value: int | None = 1, drawing_type: str,
                              lookback_bars: int = 120, max_candidates: int = 5, now=None):
    if drawing_type not in TYPES:
        raise LineError("unsupported_auto_drawing", "该绘图类型没有自动选点规则。")
    if type(lookback_bars) is not int or not 30 <= lookback_bars <= 300:
        raise LineError("invalid_auto_drawing_range", "自动选点观察范围须为30至300根日线。")
    if type(max_candidates) is not int or not 1 <= max_candidates <= 5:
        raise LineError("invalid_auto_drawing_limit", "自动选点最多返回1至5个候选。")
    closed, quality = closed_daily(rows, symbol=symbol, provider=provider, interval=interval,
                                   source_interval=source_interval, interval_value=interval_value, now=now)
    if quality["market"] is None:
        raise LineError("unsupported_auto_drawing_market", "自动选点仅支持 A／港／美股日线；仍可手动绘图。")
    window = closed[-min(4000, lookback_bars):]
    if len(window) < 35:
        raise LineError("insufficient_auto_drawing_history", "自动选点需要至少35根已收盘日线；仍可手动绘图。")
    pivots = confirmed_pivots(window, left_bars=2, right_bars=2, mode="both", limit=50)["candidates"]
    # A wide bar can be both a high and a low pivot. Its ordering is unknown.
    ambiguous = {p["time"] for p in pivots if sum(q["time"] == p["time"] for q in pivots) > 1}
    pivots = [p for p in pivots if p["time"] not in ambiguous]
    index_by_time = {str(row["time"]): index for index, row in enumerate(window)}
    atr_values = talib.ATR(np.array([float(r["high"]) for r in window]),
                           np.array([float(r["low"]) for r in window]),
                           np.array([float(r["close"]) for r in window]), timeperiod=14)
    atr = float(atr_values[-1])
    if not math.isfinite(atr) or atr <= 0:
        raise LineError("auto_drawing_atr_unavailable", "近期波动数据不足，无法可靠自动选点；仍可手动绘图。")
    candidates = []
    def add(points, side):
        if any(index_by_time.get(p["time"]) is None for p in points):
            return
        indexes = [index_by_time[p["time"]] for p in points]
        if len(window) - 1 - indexes[-1] > 30:
            return
        if any(b - a < 3 for a, b in zip(indexes, indexes[1:])):
            return
        candidates.append({"side": side, "anchors": [{"time": int(p["time"]), "price": p["price"]} for p in points],
                           "latest_anchor_time": int(points[-1]["time"]),
                           "latest_anchor_bars_ago": len(window) - 1 - indexes[-1]})
    if drawing_type == "horizontal":
        for pivot in pivots:
            add([pivot], pivot["side"])
    elif drawing_type == "trend":
        for side in ("high", "low"):
            same = [p for p in pivots if p["side"] == side]
            for first, second in zip(same, same[1:]):
                add([first, second], side)
    elif drawing_type == "abc":
        # Confirmation concerns local extrema only, never completion of a wave.
        reviews = []
        for start in range(len(pivots) - 3):
            origin, a, b, c = pivots[start:start + 4]
            points = (origin, a, b, c)
            indexes = [index_by_time[p["time"]] for p in points]
            known_at = indexes[-1] + 2
            reference_atr = float(atr_values[known_at]) if known_at < len(atr_values) else float("nan")
            atr_valid = math.isfinite(reference_atr) and reference_atr > 0
            first_leg = abs(a["price"] - origin["price"])
            retrace = abs(b["price"] - a["price"])
            final_leg = abs(c["price"] - b["price"])
            b_ratio = retrace / first_leg if first_leg else None
            c_ratio = final_leg / first_leg if first_leg else None
            down = origin["side"] == "high"
            checks = [
                ("alternating_pivots", all(x["side"] != y["side"] for x, y in zip(points, points[1:])),
                 "四点没有高低交替，不能组成该规则的 0/A/B/C。"),
                ("anchor_spacing", all(y - x >= 3 for x, y in zip(indexes, indexes[1:])),
                 "相邻锚点间隔不足3根，当前规则不接受这组过密拐点。"),
                ("total_span", indexes[-1] - indexes[0] <= 120,
                 "四点跨度超过120根；可缩小观察段，或明确指定锚点作折线标注。"),
                ("confirmation_atr", atr_valid, "末端拐点确认时的波动样本不足。"),
                ("first_leg_size", atr_valid and first_leg >= 2 * reference_atr,
                 "第一段波幅不足确认时 ATR 的2倍，未达到当前几何筛选阈值。"),
                ("b_retracement", b_ratio is not None and .3 <= b_ratio <= .8,
                 "B 段回撤不在 A 段幅度的30%–80%内，未通过当前几何规则。"),
                ("c_relative_length", c_ratio is not None and .8 <= c_ratio <= 2.5,
                 "C 段长度不在 A 段的80%–250%内，未通过当前几何规则。"),
                ("b_inside_origin", b["price"] < origin["price"] if down else b["price"] > origin["price"],
                 "B 点越过或触及起点，不符合当前 ABC 几何规则。"),
                ("c_beyond_a", atr_valid and (c["price"] < a["price"] - .25 * reference_atr if down else c["price"] > a["price"] + .25 * reference_atr),
                 "C 点没有越过 A 点至少0.25倍 ATR，不能作为当前规则的合格候选。"),
                ("recent_endpoint", len(window) - 1 - indexes[-1] <= 30,
                 "最近端点距今超过30根，不属于当前规则要求的近期候选。"),
            ]
            failed = next((i for i, check in enumerate(checks) if not check[1]), None)
            if failed is not None:
                reviews.append({"first_blocker": checks[failed][0], "message": checks[failed][2],
                    "passed_checks_before_blocker": failed,
                    "additional_blocker_count": sum(not check[1] for check in checks) - 1,
                    "passed_check_count": sum(bool(check[1]) for check in checks),
                    "points": [{"label": label, "time": int(point["time"]), "price": point["price"]}
                               for label, point in zip(("0", "A", "B", "C"), points)],
                    "eligible_for_drawing": False, "roles_are_provisional": True})
                continue
            before = len(candidates)
            add((a, b, c), "abc_down" if down else "abc_up")
            if len(candidates) > before:
                candidate = candidates[-1]
                candidate["origin"] = {"time": int(origin["time"]), "price": origin["price"]}
                evidence_points = [{"label": label, "time": int(point["time"]), "price": point["price"]}
                                   for label, point in zip(("0", "A", "B", "C"), points)]
                candidate["interpretation"] = polyline_interpretation(evidence_points, automatic=True)
                candidate["geometry_checks"] = [check[0] for check in checks]
    else:
        width = 2
        for start in range(len(pivots) - width + 1):
            points = pivots[start:start + width]
            if any(a["side"] == b["side"] for a, b in zip(points, points[1:])):
                continue
            if any(abs(a["price"] - b["price"]) < atr for a, b in zip(points, points[1:])):
                continue
            add(points, "swing")
    candidates.sort(key=lambda item: (item["latest_anchor_time"],
                                      abs(item["anchors"][-1]["price"] - item["anchors"][0]["price"])), reverse=True)
    candidates = candidates[:max_candidates]
    return {"rule_version": RULE_VERSION, "drawing_type": drawing_type, "as_of": quality["as_of"],
            "data_quality": quality, "lookback_bars": lookback_bars, "candidate_count": len(candidates),
            **({"confirmed_pivots": [{k: pivot[k] for k in ("side", "time", "price", "bars_ago")} for pivot in pivots[-8:]],
                "evaluated_bars": len(window),
                "review_sequence": max(reviews, key=lambda review: (review["passed_check_count"], review["passed_checks_before_blocker"], review["points"][-1]["time"])) if reviews else None,
                "review_selection_rule": "most_checks_passed_then_latest_not_a_wave_ranking"
                } if drawing_type == "abc" and not candidates else {}),
            "candidates": candidates, "limitations": ["confirmed_pivots_only", "abc_price_geometry_not_elliott_validation"]
            if drawing_type == "abc" else ["confirmed_pivots_only"]}

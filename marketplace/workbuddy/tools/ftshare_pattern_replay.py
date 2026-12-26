"""Replay FtShare 15-minute shape records on explicitly supplied OHLCV."""

from datetime import datetime
from math import isclose, isfinite
import re
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from core.rows import validate_rows
from tools.annotations import edit_annotation
from tools.lines import edit_horizontal_line


EXCHANGE_ZONE = ZoneInfo("Asia/Shanghai")
OHLC_FIELDS = ("open", "high", "low", "close")
SHAPE_TIME_FORMAT = "%Y-%m-%d %H:%M"
# Preserve request IDs created by the original three replay cases.
LEGACY_SHAPE_KEYS = {"双重顶": "double-top", "下降三角形": "descending-triangle", "突破缺口": "breakout-gap"}


class FtShareKeyPoint(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    time: str = Field(description="Asia/Shanghai bar open, YYYY-MM-DD HH:MM")
    price: float = Field(gt=0, allow_inf_nan=False, strict=True)


class FtShareReplayRecord(BaseModel):
    stock_code: str = Field(pattern=r"^[0-9]{6}$")
    time_basis: Literal["bar_open"] = Field(description="Time basis of the supplied key points")
    start_time: str = Field(description="Estimated display start in Asia/Shanghai, YYYY-MM-DD HH:MM")
    end_time: str = Field(description="Estimated inclusive display end in Asia/Shanghai, YYYY-MM-DD HH:MM")
    key_points: list[FtShareKeyPoint] | None = Field(default=None, max_length=32)


class FtShareDoubleTop(FtShareReplayRecord):
    pattern: Literal["双重顶"]
    neckline_price: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)


class FtShareHorizontalLevel(BaseModel):
    label: str = Field(min_length=1, max_length=48)
    price: float = Field(gt=0, allow_inf_nan=False, strict=True)


class FtShareGuide(BaseModel):
    price: float = Field(gt=0, allow_inf_nan=False, strict=True)
    color: Literal["red", "green"]


class FtSharePattern(FtShareReplayRecord):
    key_levels: list[dict] | None = None
    support_levels: list[float] | None = None
    resistance_levels: list[float] | None = None
    include_context: bool = Field(default=False, description="Keep all supplied candles outside the highlighted pattern too")
    guides: list[FtShareGuide] = Field(default_factory=list, max_length=32, description="Explicit dashed price guides from the reference chart")
    pattern: Literal[
        "V形底", "W底", "三重底", "三重顶", "上升三角形", "上升旗形", "上升楔形",
        "下降三角形", "下降旗形", "下降楔形", "双重顶", "圆弧底", "圆弧顶", "头肩底",
        "头肩顶", "对称三角形", "底部双雄", "扩散三角形", "持续缺口", "看涨三角旗",
        "看跌三角旗", "突破缺口", "箱体整理", "老鸭头", "衰竭缺口", "顶部岛形反转", "黄金坑",
    ]
    horizontal_levels: list[FtShareHorizontalLevel] = Field(
        default_factory=list, max_length=8, description="Explicit, caller-confirmed reference prices",
    )


def _source_levels(record: FtSharePattern) -> tuple[list[dict], list[list[float]]]:
    """Keep each explicit price once. A role may describe a level without pricing it."""
    by_price = {}
    bands = []

    def add(value, color):
        if type(value) in (int, float) and isfinite(value) and value > 0:
            by_price.setdefault(value, {"price": value, "color": color})

    for value in record.support_levels or []:
        add(value, "green")
    for value in record.resistance_levels or []:
        add(value, "red")
    for item in record.key_levels or []:
        # A measured height or percentage is not an absolute chart price.
        caption = " ".join(str(item.get(k) or "") for k in ("name", "role", "type", "level"))
        if any(word in caption for word in ("高度", "幅度", "涨幅", "跌幅", "百分比")):
            continue
        for key in ("price", "level", "value"):
            add(item.get(key), "blue")
        for key in ("range", "price_range", "band"):
            raw = item.get(key)
            if not isinstance(raw, str):
                continue
            match = re.fullmatch(r"\s*约?\s*(\d+(?:\.\d+)?)(?:\s*[-–—~～至/]\s*(\d+(?:\.\d+)?))?\s*", raw)
            if match:
                if match[2] and "/" not in raw:
                    bounds = sorted(float(v) for v in match.groups())
                    if 0 < bounds[0] < bounds[1] and isfinite(bounds[1]) and bounds not in bands:
                        bands.append(bounds)
                for part in match.groups():
                    if part:
                        add(float(part), "blue")
    return list(by_price.values()), bands


def _exchange_timestamp(value: str) -> int:
    try:
        parsed = datetime.strptime(value, SHAPE_TIME_FORMAT)
    except ValueError as exc:
        raise ValueError("FtShare times require YYYY-MM-DD HH:MM") from exc
    if parsed.strftime(SHAPE_TIME_FORMAT) != value:
        raise ValueError("FtShare times require YYYY-MM-DD HH:MM")
    return int(parsed.replace(tzinfo=EXCHANGE_ZONE).timestamp())


def resolve_pattern(record: FtSharePattern | FtShareDoubleTop, rows: list[dict], symbol: str, *,
                    interval: str = "minute", adjust: str = "none") -> tuple[list[dict], dict]:
    """Use the source bar's explicit open and close timestamps as a pair."""
    if interval != "minute" or adjust != "none":
        raise ValueError("FtShare pattern replay requires unadjusted 15-minute candles")
    if len(rows) > 4000:
        raise ValueError("FtShare pattern replay accepts at most 4000 candles")
    if not re.fullmatch(rf"{record.stock_code}\.(XSHE|XSHG|BJSE)", symbol):
        raise ValueError("FtShare record and exchange-qualified chart symbol must match")
    candles = validate_rows(rows, strict_prices=True, public_metrics=True)
    if any(bar["time"] - bar.get("open_time", 0) != 15 * 60 for bar in candles):
        raise ValueError("FtShare pattern replay requires explicit opens on complete 15-minute bars")
    by_open = {bar["open_time"]: bar for bar in candles}
    start = _exchange_timestamp(record.start_time)
    end = _exchange_timestamp(record.end_time)
    if start > end:
        raise ValueError("FtShare shape window end must be at or after its start")
    anchors, unresolved, warnings = [], [], []
    for index, point in enumerate(record.key_points or []):
        anchor = {"index": index, **point.model_dump()}
        try:
            opened = _exchange_timestamp(point.time)
        except ValueError:
            unresolved.append({**anchor, "reason": "invalid_point_time"})
            continue
        candle = by_open.get(opened)
        if candle is None:
            unresolved.append({**anchor, "reason": "missing_bar_open"})
            continue
        anchors.append({**anchor, "bar_close": candle["time"], "bar_open": opened})
        if not any(isclose(point.price, candle[field], rel_tol=0, abs_tol=1e-8) for field in OHLC_FIELDS):
            warnings.append({"index": index, "reason": "price_not_in_bar_ohlc"})
    if not record.key_points:
        warnings.append({"reason": "no_key_points"})
    first = min([start, *(anchor["bar_open"] for anchor in anchors)])
    last = max([end, *(anchor["bar_open"] for anchor in anchors)])
    selected = [bar for bar in candles if bar["time"] > first and bar["open_time"] <= last]
    if not selected:
        raise ValueError("Supplied 15-minute candles do not overlap the FtShare pattern window or any key point")
    if isinstance(record, FtSharePattern) and record.include_context:
        selected = candles
    if len(selected) == 1:
        # Chart analysis needs two bars. Prefer preceding context if available.
        context_start = max(0, candles.index(selected[0]) - 1)
        selected = candles[context_start:context_start + 2]
    first_local = datetime.fromtimestamp(selected[0]["open_time"], EXCHANGE_ZONE)
    last_local = datetime.fromtimestamp(selected[-1]["time"], EXCHANGE_ZONE)
    span = [bar["time"] for bar in selected if bar["time"] > start and bar["open_time"] <= end]
    return selected, {
        "highlight": {"first": span[0], "last": span[-1]} if span else None,
        "pattern": record.pattern,
        "status": "partial" if unresolved or not anchors else "complete",
        "time_basis": "bar_open",
        "shape_start": record.start_time,
        "shape_end": record.end_time,
        "display_window": {
            "start_date": first_local.date().isoformat(),
            "end_date": last_local.date().isoformat(),
            "start_time": first_local.strftime("%H:%M"),
            "end_time": last_local.strftime("%H:%M"),
        },
        "anchors": anchors,
        "unresolved": unresolved,
        "warnings": warnings,
    }


def add_pattern_annotations(payload: dict, replay: dict, record: FtSharePattern | FtShareDoubleTop) -> dict:
    window = replay["display_window"]
    result = {
        **payload, "interval_value": 15, "range_key": "custom", "display_window": window,
        "data_meta": {**payload.get("data_meta", {}), "exchange_timezone": EXCHANGE_ZONE.key},
    }
    shape_key = LEGACY_SHAPE_KEYS.get(record.pattern, record.pattern)
    request = f'ftshare-{shape_key}:{payload["symbol"]}:{replay["shape_start"]}:{replay["shape_end"]}'
    annotation_ids = set()
    for point in replay["anchors"]:
        result, created = edit_annotation(
            result, "create", kind="text_annotation", anchor_time=str(point["bar_close"]),
            anchor_price=point["price"], text=point["label"], request_id=f'{request}:{point["index"]}',
        )
        annotation_ids.add(created["id"])
    if isinstance(record, FtSharePattern) or not annotation_ids:
        # Keep the visual layer tied to its annotations across redraws and deletion.
        layer = {"name": record.pattern, "highlight": replay["highlight"],
                 "guides": [guide.model_dump() for guide in getattr(record, "guides", [])]}
        if isinstance(record, FtSharePattern):
            existing = {guide["price"] for guide in layer["guides"]}
            source_guides, bands = _source_levels(record)
            layer["guides"].extend(g for g in source_guides if g["price"] not in existing)
            if bands:
                layer["price_bands"] = bands
        if replay["unresolved"]:
            layer["unresolved_count"] = len(replay["unresolved"])
        if not annotation_ids:
            layer["point_status"] = "unmatched" if replay["unresolved"] else "not_provided"
            result["chartCommands"] = [*result["chartCommands"], {
                "type": "SET_FTSHARE_WINDOW", "interval": "minute", "ftshare_layer": layer,
            }]
        for command in result["chartCommands"]:
            if command.get("id") in annotation_ids:
                command["ftshare_layer"] = layer
    if isinstance(record, FtShareDoubleTop) and record.neckline_price is not None:
        result, _ = edit_horizontal_line(
            result, "create", price=record.neckline_price, name="颈线", request_id=f"{request}:neckline",
        )
    if isinstance(record, FtSharePattern):
        for index, level in enumerate(record.horizontal_levels):
            result, _ = edit_horizontal_line(
                result, "create", price=level.price, name=level.label, request_id=f"{request}:level:{index}",
            )
    return result

"""Read an explicitly staged chart, never an arbitrary path from an MCP caller."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from tools.ftshare_pattern_replay import FtSharePattern

MAX_BYTES = 4 * 1024 * 1024


class ChartInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    symbol: str = Field(pattern=r"^[0-9]{6}\.(XSHE|XSHG|BJSE)$")
    name: str | None = Field(default=None, max_length=80)
    interval: Literal["minute"]
    adjust: Literal["none"]
    rows: list[dict[str, int | float]] = Field(min_length=2, max_length=4000)
    ftshare_pattern: FtSharePattern
    indicators: list[str] = Field(default_factory=list, max_length=32)
    limit: int = Field(default=60, ge=2, le=4000)
    data_source: str = Field(default="external", max_length=120)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def read_chart_input(filename: str) -> ChartInput:
    if not re.fullmatch(r"[a-zA-Z0-9_\u4e00-\u9fff][a-zA-Z0-9_. \u4e00-\u9fff-]{0,119}\.json", filename):
        raise ValueError("expected a plain JSON filename")
    directory = Path.home() / "SuperKLine" / "imports"
    path = directory / filename
    for entry in (directory.parent, directory, path):
        info = entry.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("links are not accepted")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES:
        raise ValueError("expected a regular chart file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("chart changed while opening")
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("chart file too large")
    chart = ChartInput.model_validate(json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique))
    fields = {"time", "open_time", "open", "high", "low", "close", "volume"}
    if any(row.keys() != fields for row in chart.rows):
        raise ValueError("expected canonical candles")
    if any(a["time"] >= b["time"] for a, b in zip(chart.rows, chart.rows[1:])):
        raise ValueError("candles must be strictly ordered")
    return chart

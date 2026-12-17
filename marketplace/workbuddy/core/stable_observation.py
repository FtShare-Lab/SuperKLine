"""Wait briefly for read-only observations; never retry a guarded mutation."""
import asyncio
from time import monotonic

from tools.lines import LineError


async def stable_observation(read, *, wait=True, quiet_seconds=0.2, timeout_seconds=1.2, retry_inactive=False):
    started = monotonic()
    async def observe():
        while True:
            try: return read()
            except LineError as exc:
                if not wait or not retry_inactive or exc.code != "chart_view_inactive" or monotonic() - started >= timeout_seconds:
                    raise
                await asyncio.sleep(0.1)
    current = await observe()
    if not wait or current.get("state") != "ready":
        return {**current, "observation_stability": {"checked": False}}
    unchanged_since = monotonic()
    def identity(value):
        return tuple(value.get(key) for key in ("context_ref", "revision", "symbol", "interval", "source_chart_session", "state"))
    while monotonic() - started < timeout_seconds:
        await asyncio.sleep(0.1)
        latest = await observe()
        if identity(latest) != identity(current):
            unchanged_since = monotonic()
        current = latest
        if current.get("state") != "ready":
            return {**current, "observation_stability": {"checked": True, "stable": False}}
        if monotonic() - unchanged_since >= quiet_seconds:
            return {**current, "observation_stability": {"checked": True, "stable": True, "quiet_ms": round(quiet_seconds * 1000)}}
    raise LineError("chart_view_stabilizing", "图表仍在更新，请待加载或缩放结束后重新读取当前图，再继续分析或绘图；当前图未修改。")

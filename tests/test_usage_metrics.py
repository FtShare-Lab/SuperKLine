from datetime import date, timedelta
import json
import pytest
from core import usage_metrics as metrics


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setattr(metrics, "_root", lambda: tmp_path / "data")
    monkeypatch.setenv("SUPERKLINE_METRICS", "local")
    monkeypatch.delenv("FT_KLINE_HOST", raising=False)
    monkeypatch.delenv("FT_KLINE_CODEX_MEMORY_ONLY", raising=False)
    return tmp_path / "data"


def test_private_by_default(local, monkeypatch):
    metrics.record("arbitrary text")
    monkeypatch.delenv("SUPERKLINE_METRICS")
    metrics.record("chart")
    assert not local.exists()


def test_host_activity_and_permissions(local, monkeypatch):
    for event in ["history_denied", "oauth_ok", "public", "news_denied"]:
        metrics.record(event)
    assert metrics.snapshot()["rows"][0]["active"] == 0
    assert metrics.snapshot()["rows"][0]["level"] == "unknown"
    metrics.record("chart")
    metrics.record("chart")
    metrics.record("daily")
    monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "1")
    metrics.record("draw")
    metrics.record("history")
    metrics.record("news")
    monkeypatch.setenv("FT_KLINE_HOST", "workbuddy")
    metrics.record("scan")
    metrics.record("realtime")
    metrics.record("history")
    rows = metrics.snapshot()["rows"]
    assert [(r["host"], r["active"], r["level"]) for r in rows] == [
        ("dsh", 1, "daily"), ("codex", 1, "news"), ("workbuddy", 1, "realtime")]
    assert rows[0]["counts"]["chart"] == 2


def test_expiry_and_storage_failure(local, monkeypatch):
    today = date.today()
    monkeypatch.setattr(metrics, "_today", lambda: today - timedelta(days=30))
    metrics.record("chart")
    monkeypatch.setattr(metrics, "_today", lambda: today)
    metrics.record("draw")
    assert len(json.loads((local / "dsh.json").read_text())) == 1
    monkeypatch.setattr(metrics, "_root", lambda: local / "dsh.json")
    metrics.record("scan")


def test_ui_bounded_opt_in_only_and_first_visible(local, monkeypatch):
    monkeypatch.delenv("SUPERKLINE_METRICS")
    metrics.record_ui(["pattern_query"])
    assert not local.exists()
    monkeypatch.setenv("SUPERKLINE_METRICS", "local")
    for invalid in [None, {}, ["chart_attempt", "oauth_ok"], ["oauth_header"], ["ref_unknown"], [{}], ["draw_ui"] * 33]:
        assert not metrics.record_ui(invalid)["ok"]
    assert not local.exists()
    for _ in range(2):
        metrics.record_ui(["chart_attempt", "open_ui", "chart_visible", "visible_ui", "ref_pattern"])
    row, = metrics.snapshot()["rows"]
    assert row["active"] == 1
    assert row["counts"] == dict(chart_attempt=2, open_ui=2, chart_visible=2, visible_ui=2,
                                 first_attempt=1, first_visible=1, ref_pattern=2)


def test_ftai_home_export(local, monkeypatch):
    from core.referral import ftshare_referral_url
    with monkeypatch.context() as m:
        m.setenv("FT_KLINE_HOST", "ftai-desktop")
        m.setattr(metrics, "_root", lambda: local.parent / "superkline-ftai/profile/.config/superkline-metrics")
        metrics.record("ftai_host_auth")
        metrics.record_ui(["pattern_denied", "ref_pattern"])
        assert ftshare_referral_url("https://ftai.chat/", campaign=metrics.host()).endswith("utm_campaign=ftai-desktop")
    row, = metrics.snapshot()["rows"]
    assert row["host"] == "ftai-desktop" and row["active"] == 0
    assert row["counts"] == {"ftai_host_auth": 1, "pattern_denied": 1, "ref_pattern": 1}


def test_mcp_counts_are_disjoint_from_product_events(local, monkeypatch):
    import asyncio
    from types import SimpleNamespace

    @metrics.track_tool("rows")
    async def action(*, data_source):
        if data_source == "invalid":
            raise ValueError("no payload in metrics")
        return SimpleNamespace(isError=data_source == "failed")

    async def exercise():
        await action(data_source="ftshare-mcp")
        await action(data_source="failed")
        with pytest.raises(ValueError):
            await action(data_source="invalid")

    times = iter([0, 4, 5, 6, 7, 8])
    monkeypatch.setattr(metrics, "time", SimpleNamespace(monotonic=lambda: next(times)))
    asyncio.run(exercise())
    row, = metrics.snapshot()["rows"]
    assert row["active"] == 0
    assert row["counts"] == {"mcp_rows": 3, "mcp_reuse": 1, "mcp_slow": 1, "mcp_failed": 2}
    assert not metrics.record_ui(["mcp_analyze"])["ok"]

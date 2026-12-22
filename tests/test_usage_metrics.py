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

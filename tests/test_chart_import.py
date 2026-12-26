import asyncio
import json
from pathlib import Path
from unittest.mock import patch

import pytest

import server
from test_ftshare_pattern_replay import sample_replay
from tools.chart_import import MAX_BYTES


@pytest.fixture
def staged(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    path = tmp_path / "SuperKLine" / "imports" / "回放 01.json"
    path.parent.mkdir(parents=True)
    rows, record = sample_replay()
    record.pop("neckline_price")
    record["key_points"] = record["key_points"][2:6]
    record.update(start_time=record["key_points"][0]["time"], end_time=record["key_points"][-1]["time"])
    obj = dict(symbol="600001.XSHG", interval="minute", adjust="none", rows=rows, ftshare_pattern=record)
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path, obj


def test_json_import_preserves_originals_and_uses_one_publish(staged):
    path, obj = staged
    original = path.read_bytes()
    with patch("server.publish_chart", return_value=("test", "")) as pub, patch("server.record_usage"):
        result = asyncio.run(server.import_ftshare_chart(path.name, include_context=True))
        pub.assert_called_once()
        assert result.structuredContent["shape_import"]["status"] == "complete"
        assert result.structuredContent["count"] == 11 and result.structuredContent["chart_ready"]
        assert "ma" in pub.call_args.args[0]["indicators"]
        commands = pub.call_args.args[0]["chartCommands"]
        annotations = [a for a in commands if a["type"] == "DRAW_AGENT_ANNOTATION"]
        assert len({a["id"] for a in annotations}) == 4
        assert [(a["time"], a["price"]) for a in annotations] == [(r["time"], r["high"]) for r in obj["rows"][2:6]]
        assert annotations[0]["ftshare_layer"]["highlight"] == dict(first=obj["rows"][2]["time"], last=obj["rows"][5]["time"])
        assert asyncio.run(server.import_ftshare_chart(path.name)).structuredContent["count"] == 4
    assert path.read_bytes() == original
    path.write_text(json.dumps({**obj, "indicators": []}))
    with patch("server.publish_chart", return_value=("test", "")) as pub:
        asyncio.run(server.import_ftshare_chart(path.name))
        assert pub.call_args.args[0]["indicators"] == []


def test_json_import_rejects_paths_and_invalid_input_without_echo(staged):
    path, obj = staged
    outside = path.parent.parent / "other.json"
    outside.write_bytes(path.read_bytes())
    with patch("server.publish_chart") as publish:
        for name in ("../other.json", "..\\other.json", str(outside), "missing.json", "bad.csv", "https://test.invalid/a.json"):
            assert asyncio.run(server.import_ftshare_chart(name)).isError
        for bad in (b"{", b'{"x":1,"x":2}', b"x" * (MAX_BYTES + 1),
                    json.dumps({**obj, "unexpected": "private-value"}).encode(),
                    json.dumps({**obj, "rows": obj["rows"] * 2}).encode(),
                    json.dumps({**obj, "rows": obj["rows"][::-1]}).encode()):
            path.write_bytes(bad)
            res = asyncio.run(server.import_ftshare_chart(path.name))
            assert res.isError and "private-value" not in str(res)
        publish.assert_not_called()


def test_json_import_rejects_links(staged):
    path, _ = staged
    outside = path.rename(path.parent.parent / "outside.json")
    try:
        path.symlink_to(outside)
    except OSError:
        pytest.skip("symlinks unavailable")
    assert asyncio.run(server.import_ftshare_chart(path.name)).isError

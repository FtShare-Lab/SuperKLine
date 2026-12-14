from tools.watchlist import MAX_ITEMS, get_watchlist_state, save_watchlist_state


def test_watchlist_persists_across_independent_reads(tmp_path, monkeypatch):
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    saved = save_watchlist_state({
        "groups": [{"id": "default", "name": "默认分组"}, {"id": "etf", "name": "ETF"}],
        "items": [
            {"symbol": "510300.XSHG", "name": "沪深300ETF", "groupId": "etf"},
            {"symbol": "600519.XSHG", "name": "贵州茅台", "groupId": "default"},
        ],
        "activeGroupId": "etf",
        "sort": "change_desc",
    })
    assert saved["ok"]
    restored = get_watchlist_state()
    assert restored["revision"] == 1
    assert restored["activeGroupId"] == "etf"
    assert [item["symbol"] for item in restored["items"]] == ["510300.XSHG", "600519.XSHG"]


def test_watchlist_normalizes_invalid_groups_and_duplicates(tmp_path, monkeypatch):
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    result = save_watchlist_state({
        "groups": [{"id": "sector", "name": "行业"}],
        "items": [
            {"symbol": "600519.XSHG", "name": "贵州茅台", "groupId": "sector"},
            {"symbol": "600519.XSHG", "name": "重复", "groupId": "sector"},
            {"symbol": "bad", "name": "无效分组", "groupId": "missing"},
        ],
    })
    assert result["ok"]
    state = result["watchlist"]
    assert state["groups"][0]["id"] == "default"
    assert state["items"] == [{"symbol": "600519.XSHG", "name": "贵州茅台", "groupId": "sector"}]


def test_watchlist_capacity_is_200_items(tmp_path, monkeypatch):
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    items = [
        {"symbol": f"{index:06d}.XSHG", "name": f"symbol-{index}", "groupId": "default"}
        for index in range(MAX_ITEMS + 5)
    ]
    result = save_watchlist_state({
        "groups": [{"id": "default", "name": "默认分组"}],
        "items": items,
    })
    assert result["ok"]
    assert MAX_ITEMS == 200
    assert len(result["watchlist"]["items"]) == 200


def test_watchlist_rejects_stale_revision_without_overwriting_newer_state(tmp_path, monkeypatch):
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    first = save_watchlist_state({
        "revision": 0,
        "groups": [{"id": "default", "name": "默认分组"}],
        "items": [{"symbol": "600519.XSHG", "name": "贵州茅台", "groupId": "default"}],
    })
    assert first["ok"]
    stale = save_watchlist_state({
        "revision": 0,
        "groups": [{"id": "default", "name": "默认分组"}],
        "items": [{"symbol": "000001.XSHE", "name": "平安银行", "groupId": "default"}],
    })
    assert stale["ok"] is False
    assert stale["error"] == "watchlist_conflict"
    assert [item["symbol"] for item in stale["watchlist"]["items"]] == ["600519.XSHG"]


def test_shared_snapshot_is_strict_and_does_not_repair_corrupt_storage(tmp_path, monkeypatch):
    import json
    from tools.watchlist import read_watchlist_snapshot
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    absent = read_watchlist_snapshot()
    assert absent["ok"] and absent["watchlist"]["items"] == []
    assert absent["scope"]["kind"] == "configured_storage"
    assert str(tmp_path) not in json.dumps(absent)
    path = tmp_path / "watchlist-v1.json"
    for body in [b"broken-json", b"[]", json.dumps({"version": 1, "groups": [], "items": [{"symbol": "TEST.X", "groupId": "missing"}]}).encode()]:
        path.write_bytes(body)
        result = read_watchlist_snapshot()
        assert result["error"] == "watchlist_storage_invalid"
        assert "watchlist" not in result
        assert path.read_bytes() == body
    path.write_text('{"version":2}')
    assert read_watchlist_snapshot()["error"] == "watchlist_schema_unsupported"


def test_shared_snapshot_preserves_existing_client_state_without_writes(tmp_path, monkeypatch):
    from tools.watchlist import read_watchlist_snapshot
    monkeypatch.setenv("DSH_KLINE_STATE_DIR", str(tmp_path))
    saved = save_watchlist_state({"groups": [{"id": "default", "name": "A"}, {"id": "long", "name": "B"}], "items": [
        {"symbol": "600036.XSHG", "name": "招商银行", "groupId": "default"},
        {"symbol": "600036.XSHG", "name": "招商银行", "groupId": "long"},
    ]})
    path = tmp_path / "watchlist-v1.json"
    body, mtime = path.read_bytes(), path.stat().st_mtime_ns
    result = read_watchlist_snapshot()
    assert result["watchlist"] == saved["watchlist"] == get_watchlist_state()
    assert path.read_bytes() == body and path.stat().st_mtime_ns == mtime

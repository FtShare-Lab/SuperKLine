import sqlite3

import pytest

from codex_runtime.workbuddy_store import WorkBuddyStore
from test_codex_v060 import payload
from tools.lines import LineError


def add_line(store, state, price=110):
    ref = state.context_ref
    edit = store.prepare(ref, state.revision, state.chart_session, "TEST.X", "edit-" + str(price),
                         {"kind": "horizontal_line", "action": "create", "price": price})
    token = edit["candidate_chart_session"]
    store.apply(ref, token)
    return token


def confirm(store, state, token):
    return store.acknowledge(state.context_ref, token, rendered=True, rendered_revision=state.revision,
                             rendered_session=state.chart_session)


def test_workbuddy_only_confirmed_drawings_and_fresh_edit_authority(tmp_path):
    store = WorkBuddyStore(tmp_path)
    a = store.create(payload())
    b = store.create(payload())
    a.session_key = "never-save"
    a.watchlist["items"] = ["private"]
    token = add_line(store, a)
    assert WorkBuddyStore(tmp_path).context(a.context_ref)["drawings"] == []
    confirm(store, a, token)
    before = store.context(a.context_ref)["drawings"]
    restored = WorkBuddyStore(tmp_path)
    c = restored._state(a.context_ref)
    assert c.revision > a.revision and c.chart_session != a.chart_session
    assert c.session_key is None and not c.watchlist["items"] and not c.app_instances and not c.candidates
    assert restored.context(b.context_ref)["drawings"] == []
    assert restored.context(a.context_ref)["drawings"] == before
    with pytest.raises(LineError):
        restored.apply(a.context_ref, token)
    with pytest.raises(LineError):
        restored.prepare(a.context_ref, a.revision, a.chart_session, "TEST.X", "stale",
                         {"kind":"horizontal_line", "action":"create", "price":105})
    confirm(restored, c, add_line(restored, c, 111))
    assert len(WorkBuddyStore(tmp_path).context(a.context_ref)["drawings"]) == 2
    raw = store.path.read_bytes()
    for value in (a.context_ref, a.chart_session, token, "TEST.X", "never-save", "private"):
        assert value.encode() not in raw


def test_workbuddy_invalid_expired_and_conflicting_snapshots(tmp_path):
    first = WorkBuddyStore(tmp_path)
    a = first.create(payload())
    ref = a.context_ref
    other = WorkBuddyStore(tmp_path)
    b = other._state(ref)
    prepared = other.prepare(ref, b.revision, b.chart_session, "TEST.X", "parallel",
                             {"kind": "horizontal_line", "action": "create", "price": 120})
    confirm(first, a, add_line(first, a))
    with pytest.raises(LineError):
        other.apply(ref, prepared["candidate_chart_session"])
    assert other.context(ref)["drawings"][0]["price"] == 110
    assert WorkBuddyStore(tmp_path).context(ref)["drawings"][0]["price"] == 110
    with sqlite3.connect(first.path) as db:
        db.execute("UPDATE charts SET body=randomblob(128)")
    with pytest.raises(LineError):
        WorkBuddyStore(tmp_path).context(ref)
    with sqlite3.connect(first.path) as db:
        db.execute("UPDATE charts SET saved=0")
    WorkBuddyStore(tmp_path)
    with sqlite3.connect(first.path) as db:
        assert db.execute("SELECT count(*) FROM charts").fetchone()[0] == 0


@pytest.mark.parametrize("panel_visible", [True, False])
def test_waiting_chart_receives_commit_before_model_result(monkeypatch, tmp_path, panel_visible):
    import asyncio
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    chart = store.create(payload())
    panel = "wb-receipt-panel"
    surface = "fullscreen" if panel_visible else "inline"
    args = dict(context_ref=chart.context_ref, session=chart.chart_session,
                check_edit=True, panel=panel_visible, panel_rendered=panel_visible,
                display=dict(session=chart.chart_session, revision=chart.revision,
                             symbol="TEST.X", rendered=True, visible=True, surface=surface))

    async def exercise():
        await server.ft_kline_app_action("observe", args, panel)
        waiting = asyncio.create_task(server.ft_kline_app_action(
            "observe", {**args, "wait_for_edit": True}, panel))
        await asyncio.sleep(0)
        assert not waiting.done()
        token = add_line(store, chart)
        status = asyncio.create_task(server._drawing_result(
            {"state_commit": True, "context_ref": chart.context_ref,
             "candidate_chart_session": token}, "edit"))
        delivery = (await asyncio.wait_for(waiting, timeout=1)).structuredContent
        assert delivery["candidate_chart_session"] == token
        assert delivery["chart_session"] == chart.chart_session
        assert not status.done()
        receipt = await server.ft_kline_app_action("ack_render", {
            "context_ref": chart.context_ref, "candidate_chart_session": token,
            "rendered": True, "rendered_revision": chart.revision, "rendered_session": chart.chart_session,
            "surface": surface,
            "lifecycle": [{"seq": 1, "at": 123, "event": "edit_ack_sent", "revision": chart.revision, "extra": token}],
        }, panel)
        assert not receipt.isError
        result = (await status).structuredContent
        assert result["ui_receipt"] == "rendered"
        assert result["can_undo"]
        events = store.frame_events(chart.context_ref)
        assert [event["event"] for event in events] == [
            "edit_commit_wait",
            "edit_observe_reply_panel" if panel_visible else "edit_observe_reply_inline", "edit_ack_sent",
            "edit_ack_arrived", "edit_ack_saved", "edit_reply_rendered",
        ]
        assert all(event["revision"] == chart.revision for event in events)
        assert token not in str(events)
        assert not chart.workbuddy_edit_watchers
        # A reported panel/visible chart with no in-flight observation must
        # not spend the full confirmation window waiting for host delivery.
        token = add_line(store, chart, 111)
        pending = await asyncio.wait_for(server._drawing_result(
            {"state_commit": True, "context_ref": chart.context_ref,
             "candidate_chart_session": token}, "edit"), timeout=0.5)
        assert pending.structuredContent["ui_receipt"] == "not_reported"
        assert store.frame_events(chart.context_ref)[-2]["event"] == "edit_commit_no_watcher"

    asyncio.run(exercise())


def test_panel_visibility_requires_live_matching_renderer(monkeypatch, tmp_path):
    import asyncio
    import codex_server as server
    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    chart = store.create(payload())
    other = store.create(payload())

    def observe(state, owner="inline", **extra):
        args = dict(context_ref=state.context_ref, check_edit=True, session=state.chart_session)
        result = asyncio.run(server.ft_kline_app_action("observe", {**args, **extra}, "wb-view-" + owner))
        return result.structuredContent.get("panel_visible", False)

    observe(chart, "panel", panel=True, panel_rendered=False)
    assert not observe(chart)
    observe(chart, "panel", panel=True, panel_rendered=True, session="stale")
    assert not observe(chart)
    assert not observe(chart, "panel", panel=True, panel_rendered=True)
    assert observe(chart)
    assert not observe(other, "other")
    owner, session, seen = chart.panel_seen
    chart.panel_seen = owner, session, seen - 9
    assert not observe(chart)


def test_restored_tabs_preserve_complex_anchors(tmp_path):
    store = WorkBuddyStore(tmp_path)
    a = store.create(payload())
    ref = a.context_ref
    bars = a.payload["chartCommands"][0]["rows"]
    anchors = dict(start_time=str(bars[0]["time"]), start_price=100,
                   end_time=str(bars[10]["time"]), end_price=110)
    edits = [dict(kind="trend_line", action="create", name="L", **anchors),
             dict(kind="channel", action="create", name="LC", **anchors,
                  parallel_time=str(bars[5]["time"]), parallel_price=108)]
    edit = store.prepare(ref, 1, a.chart_session, "TEST.X", "shapes",
                         dict(kind="drawing_batch", action="create", edits=edits))
    token = edit["candidate_chart_session"]
    store.apply(ref, token)
    confirm(store, a, token)
    original = store.chart_payload(ref)
    assert WorkBuddyStore(tmp_path).chart_payload(ref)["chartCommands"] == original["chartCommands"]
    store.claim(ref, "workbuddy-panel-test")
    store.sync_view(ref, {**payload(), "symbol": "OTHER.X", "local_render": True},
                    app_instance="workbuddy-panel-test")
    a.inactive_charts["TEST.X"] = original
    store.save_view(a)
    restored = WorkBuddyStore(tmp_path)
    assert restored.context(ref)["drawings"] == []
    tab = restored._state(ref).inactive_charts["TEST.X"]
    assert tab["chartCommands"] == original["chartCommands"]
    assert "chart_session" not in tab and "context_ref" not in tab
    restored.claim(ref, "workbuddy-panel-test")
    restored.sync_view(ref, {**tab, "local_render": True}, app_instance="workbuddy-panel-test")
    current = restored._state(ref)
    current.inactive_charts.clear()
    restored.save_view(current)
    assert restored.context(ref)["drawing_history"]["history_direction"] == "undo"
    drawings = restored.context(ref)["drawings"]

    def execute(store, operation):
        state = store._state(ref)
        change = store.prepare(ref, state.revision, state.chart_session, "TEST.X", "step-" + str(state.revision), operation)
        key = change["candidate_chart_session"]
        store.apply(ref, key)
        confirm(store, state, key)
        return key

    update = dict(kind="drawing_batch", action="create", edits=[
        dict(kind=d["kind"], object_id=d["id"], action="update", name="new" + d["kind"], color="red")
        for d in drawings])
    previous = execute(restored, update)
    changed = restored.context(ref)["drawings"]
    assert changed != drawings
    for direction, expected in [("undo", drawings), ("redo", changed), ("undo", drawings)]:
        reopened = WorkBuddyStore(tmp_path)
        hint = reopened.context(ref)["drawing_history"]
        assert hint["history_direction"] == direction and hint["history_session"] != previous
        with pytest.raises(LineError):
            execute(reopened, dict(kind="drawing_history", action="update", **{**hint, "history_session": previous}))
        execute(reopened, dict(kind="drawing_history", action="update", **hint))
        assert reopened.context(ref)["drawings"] == expected
        previous = hint["history_session"]
    state = reopened._state(ref)
    state.payload["chartCommands"][0]["rows"][0]["volume"] += 1
    assert "drawing_history" not in reopened.context(ref)
    with pytest.raises(LineError):
        execute(reopened, dict(kind="drawing_history", action="update", history_direction="redo", history_session=previous))


def test_workbuddy_key_scope(monkeypatch, tmp_path):
    import asyncio
    import json
    import secrets
    import codex_server as server
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.delenv("FTSHARE_API_KEY", raising=False)
    monkeypatch.delenv("FTSHARE_API_KEY_FILE", raising=False)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "STORE", store)
    a, b = store.create(payload()), store.create(payload())
    mock = secrets.token_hex(24)
    args = {"context_ref": a.context_ref, "api_key": mock}
    reply = asyncio.run(server.ft_kline_app_action("configure_session_key", args, "test-app-workbuddy"))
    assert mock not in str(reply)
    assert server._credential_choice(a.context_ref)[1] == "session"
    assert server._credential_choice(b.context_ref)[1] == "none"
    monkeypatch.setattr(server, "STORE", WorkBuddyStore(tmp_path))
    assert server._credential_choice(a.context_ref)[1] == "none"
    path = tmp_path / "mock.json"
    path.touch(mode=0o600)
    path.write_text(json.dumps({"version": 1, "api_key": mock}))
    monkeypatch.setenv("FTSHARE_API_KEY_FILE", str(path))
    for state in [a, b]:
        assert server._credential_choice(state.context_ref)[1] == "external_file"
    path.unlink()
    assert server._credential_choice(b.context_ref)[1] == "none"


@pytest.mark.parametrize("host,other", [("workbuddy", "codex"), ("codex", "workbuddy")])
def test_host_shared_settings_across_processes_and_clear(monkeypatch, tmp_path, host, other):
    workbuddy = host == "workbuddy"
    source = host + "_store"
    import asyncio
    import os
    import secrets
    import subprocess
    import sys
    import codex_server as server
    from codex_runtime import host_credentials as credentials
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path))
    monkeypatch.setenv("FT_KLINE_CODEX_MEMORY_ONLY", "1")
    monkeypatch.delenv("FTSHARE_API_KEY", raising=False)
    monkeypatch.delenv("FTSHARE_API_KEY_FILE", raising=False)
    monkeypatch.setattr(server, "WORKBUDDY", workbuddy)
    store = WorkBuddyStore(tmp_path / "charts") if workbuddy else server.CodexChartStore()
    monkeypatch.setattr(server, "STORE", store)
    first, second = store.create(payload()), store.create(payload())
    shared, temporary = secrets.token_hex(24), secrets.token_hex(24)
    def probe():
        return {"ok": os.environ.get("FTSHARE_API_KEY") in (shared, temporary), "error": "invalid_key"}
    monkeypatch.setattr(server, "test_ftshare_connection", probe)

    def action(state, name, **args):
        response = asyncio.run(server.ft_kline_app_action(name, {"context_ref": state.context_ref, **args},
                                                           "wb-app-" + state.context_ref))
        assert shared not in str(response) and temporary not in str(response)
        return response.structuredContent

    def fresh(host, expected):
        code = """import codex_server as s, asyncio, sys
info = asyncio.run(s.data_source_status()).structuredContent['providers']['ftshare']
assert info['credential_source'] == sys.argv[1]
assert info['configured'] == info['persistent'] == (sys.argv[1] != 'none')
"""
        subprocess.run([sys.executable, "-c", code, expected], check=True,
                       env={**os.environ, "FT_KLINE_HOST": host, "FT_KLINE_CLIENT": "desktop"})

    save = action(first, "configure_session_key", api_key=shared, persist=True)
    assert save["persistent"] and save["can_clear"]
    assert "FTSHARE_API_KEY" not in os.environ
    path = credentials._path(workbuddy)
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700
    assert action(second, "data_source_status")["providers"]["ftshare"]["credential_source"] == source
    assert server._credential_choice(second.context_ref)[0] == shared
    fresh(host, source)
    fresh(other, "none")
    assert not action(first, "configure_session_key", api_key="bad-test", persist=True)["ok"]
    assert credentials.read(workbuddy) == shared
    assert not action(first, "clear_session_key")["ok"]
    assert action(first, "configure_session_key", api_key=temporary, persist=False, test_connection=True)["credential_source"] == "session"
    assert server._credential_choice(second.context_ref)[0] == shared
    assert action(first, "clear_session_key", clear_source="session")["persistent"]
    monkeypatch.setenv("FTSHARE_API_KEY", temporary)
    assert not action(first, "clear_session_key", clear_source=source)["ok"]
    assert not action(first, "configure_session_key", api_key=temporary, persist=True)["ok"]
    assert credentials.read(workbuddy) == shared
    monkeypatch.delenv("FTSHARE_API_KEY")
    assert action(second, "clear_session_key", clear_source=source)["ok"]
    assert not path.exists()
    assert server._credential_choice(first.context_ref)[1] == "none"
    fresh(host, "none")


def test_reopen_original_after_restart(monkeypatch, tmp_path):
    import asyncio
    import codex_server as server

    original = WorkBuddyStore(tmp_path)
    state = original.create(payload())
    old = add_line(original, state)
    confirm(original, state, old)
    restarted = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "STORE", restarted)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setenv("FT_KLINE_WORKBUDDY_SURFACE", "panel")

    def reopen(ref):
        return asyncio.run(server.reopen_chart(ref))

    assert reopen("unknown").isError
    response = reopen(state.context_ref)
    data = response.structuredContent
    assert response.meta and data["restored_snapshot_at"]
    assert data["chart_payload"]["context_ref"] == state.context_ref
    assert data["revision"] > state.revision and "candidate_chart_session" not in data
    assert restarted.context(state.context_ref)["drawings"] == original.context(state.context_ref)["drawings"]
    current = restarted._state(state.context_ref)
    assert current.panel_launch_until > 0
    args = {"context_ref": state.context_ref, "mount_session": current.chart_session}
    mount = asyncio.run(server.ft_kline_app_action("observe", args, "wb-reopen-panel"))
    assert mount.structuredContent["launch_panel"]
    refreshed = asyncio.run(server.get_chart_context(state.context_ref, wait_for_stable=False))
    hint = refreshed.structuredContent["drawing_history"]
    assert hint["history_direction"] == "undo" and hint["history_session"] != old
    read = {"context_ref": state.context_ref, "session": current.chart_session,
            "panel": True, "check_edit": True, "include_history": True}
    panel = asyncio.run(server.ft_kline_app_action("observe", read, "wb-reopen-panel"))
    assert panel.structuredContent["drawing_history"] == hint
    with pytest.raises(LineError):
        restarted.prepare(state.context_ref, current.revision, current.chart_session, "TEST.X", "stale-undo",
                          {"kind": "drawing_history", "action": "update", "history_direction": "undo",
                           "history_session": old})
    token = add_line(restarted, current, 111)
    revision = current.revision
    pending = reopen(state.context_ref).structuredContent
    assert pending["candidate_chart_session"] == token and pending["ui_receipt"] == "not_reported"
    assert pending["revision"] == current.revision == revision


def test_frame_diagnostics_survive_remount_without_leaking_authority(tmp_path, monkeypatch):
    import asyncio
    import json
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "STORE", store)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    chart = store.create(payload())
    other = store.create(payload())
    ref = chart.context_ref

    def read(detail="full"):
        return asyncio.run(server.get_chart_context(ref, wait_for_stable=False, detail=detail)).structuredContent

    def observe(owner, names, rendered=True):
        state = store._state(ref)
        events = [dict(seq=i, at=100+i, event=name, extra=ref) for i, name in enumerate(names, 1)]
        report = dict(session=state.chart_session, revision=state.revision, symbol="TEST.X",
                      surface="fullscreen", rendered=rendered, visible=rendered)
        args = dict(context_ref=ref, surface="fullscreen", lifecycle=events, display=report)
        assert not asyncio.run(server.ft_kline_app_action("observe", args, owner)).isError

    owner = "wb-origin-instance"
    observe(owner, ["child-frame", "result", "mount"])
    assert read()["chart_display"]["visible"] is True
    observe(owner, ["child-frame", "result", "mount", "hidden"], rendered=False)
    assert read()["chart_display"]["rendered"] is None
    observe(owner, ["child-frame", "result", "mount", "hidden", "visible", ref])
    store.close(ref, app_instance=owner)
    observe("wb-next-instance", ["iframe", "result", "mount"])
    events = read()["frame_events"]
    assert [e["event"] for e in events] == [
        "child-frame", "result", "mount", "hidden", "visible", "close", "iframe", "result", "mount"]
    assert events[0]["frame"] == events[4]["frame"] != events[-1]["frame"]
    assert ref not in json.dumps(events) and owner not in json.dumps(events)
    assert "frame_events" not in read("summary")
    assert not store.frame_events(other.context_ref)
    assert not WorkBuddyStore(tmp_path).frame_events(ref)


def test_workbuddy_only_unmounted_analysis_can_pass_launch_to_first_edit(tmp_path, monkeypatch):
    import asyncio
    import time
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    monkeypatch.setenv("FT_KLINE_WORKBUDDY_SURFACE", "panel")

    def mount(state):
        args = {"context_ref": state.context_ref, "mount_session": state.chart_session}
        return asyncio.run(server.ft_kline_app_action("observe", args, "wb-edit-card")).structuredContent

    for claimed in (True, False):
        chart = server._attach_chart({"ok": True, "chart_payload": payload()})
        state = store._state(chart["context_ref"])
        if claimed:
            assert mount(state)["launch_panel"]
        else:
            state.panel_launch_until = time.monotonic() - 1
        token = add_line(store, state)
        assert bool(mount(state).get("launch_panel")) is not claimed
        if not claimed:
            args = {"context_ref": state.context_ref, "chart_session": state.chart_session,
                    "revision": state.revision, "automatic": True}
            opened = asyncio.run(server.ft_kline_app_action("open_panel", args, "wb-edit-card"))
            assert opened.structuredContent["ok"]
        store.apply(state.context_ref, token)
        assert not mount(state).get("launch_panel")
        confirm(store, state, token)
        add_line(store, state, 111)
        assert not mount(state).get("launch_panel")


def test_live_panel_ack_is_returned_with_commit(tmp_path, monkeypatch):
    import asyncio
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    state = store.create(payload())
    ref = state.context_ref
    owner = "wb-panel-receipt"
    store.claim(ref, owner)
    token = store.prepare(ref, state.revision, state.chart_session, "TEST.X", "draw-once",
                          {"kind": "horizontal_line", "action": "create", "price": 110})["candidate_chart_session"]

    async def exercise():
        observing = asyncio.create_task(server.ft_kline_app_action("observe", {
            "context_ref": ref, "session": state.chart_session, "check_edit": True,
            "panel": True, "panel_rendered": True, "wait_for_edit": True,
        }, owner))
        await asyncio.sleep(0)
        committing = asyncio.create_task(server.apply_chart_edit(ref, token))
        observed = (await observing).structuredContent
        assert observed["candidate_chart_session"] == token
        assert not committing.done()
        report = dict(session=state.chart_session, revision=state.revision, symbol="TEST.X",
                      surface="fullscreen", rendered=True, visible=True)
        args = dict(context_ref=ref, candidate_chart_session=token, rendered=True, display=report,
                    rendered_session=state.chart_session, rendered_revision=state.revision)
        ack = await server.ft_kline_app_action("ack_render", args, owner)
        assert not ack.isError
        result = (await committing).structuredContent
        assert result["ui_receipt"] == "rendered" and result["chart_display"]["visible"] is True
        assert result["history_session"] == token and not result["pixel_verified"]
        assert state.revision == 2
        assert (await server.get_chart_edit_status(ref, token)).structuredContent["current_edit"]

    asyncio.run(exercise())


def test_comparison_peer_isolation_and_restore(tmp_path, monkeypatch):
    from codex_runtime import analysis
    from test_codex_v060 import rows
    requested = []

    def fetch(symbol, **options):
        requested.append(symbol)
        assert options["adjust"] == "none" and options["interval"] == "day"
        if symbol == "BAD":
            raise ValueError("private upstream message")
        return dict(ok=True, symbol=symbol, rows=rows(), adjust="forward" if symbol == "OTHER" else "none")

    monkeypatch.setattr(analysis, "resolve_symbol", lambda symbol: (symbol.upper(), symbol, None))
    monkeypatch.setattr(analysis, "fetch_candles", fetch)
    data = dict(ok=True, symbol="TEST.X", interval="day", adjust="none", chart_payload=payload())
    from tools.comparisons import attach_comparisons
    data["chart"] = {"rows": rows()}
    attach_comparisons(data, ["peer", "PEER", "test.x", "BAD", "OTHER"], limit=20,
                       resolve_symbol=analysis.resolve_symbol, fetch_candles=fetch)
    assert data["comparison_period"]["common_bars"] == 20
    assert requested == ["PEER", "BAD", "OTHER"]
    assert [x.get("error") for x in data["comparisons"]] == [None, "duplicate_symbol", "duplicate_symbol",
                                                             "comparison_unavailable", "comparison_metadata_mismatch"]
    store = WorkBuddyStore(tmp_path)
    state = store.create(data["chart_payload"])
    token = add_line(store, state)
    confirm(store, state, token)
    restored = WorkBuddyStore(tmp_path)._state(state.context_ref)
    assert restored.payload["symbol"] == "TEST.X"
    [overlay] = [c for c in restored.payload["chartCommands"] if c["type"] == "SET_COMPARISON_SERIES"]
    assert len(overlay["series"]) == 1 and len(overlay["series"][0]["rows"]) == 20


def test_receipt_wait_includes_delayed_visibility(tmp_path, monkeypatch):
    import asyncio
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    state = store.create(payload())
    token = add_line(store, state)
    store.claim(state.context_ref, "workbuddy-delay-test")
    confirm(store, state, token)

    async def exercise():
        read = asyncio.create_task(server.get_chart_edit_status(state.context_ref, token, 1500))
        await asyncio.sleep(0)
        assert not read.done()
        server._record_display(state, "workbuddy-delay-test", dict(session=state.chart_session, revision=state.revision,
                               symbol="TEST.X", surface="fullscreen", rendered=True, visible=True))
        result = (await asyncio.wait_for(read, .8)).structuredContent
        assert result["can_undo"] and result["chart_display"]["visible"] is True
        assert result["ui_receipt"] == "rendered"
    asyncio.run(exercise())


def test_common_period_uses_only_joint_sessions_for_ranking():
    from tools.comparisons import _returns
    main = dict(symbol="TEST.X", name="Primary", rows=[dict(time=i, close=i*10) for i in [1, 2, 3, 4]])
    peer = dict(symbol="OTHER.X", name="Peer", rows=[dict(time=i, close=i*i) for i in [2, 3, 5]])
    result = _returns(main, [peer], True)
    assert (result["start"], result["end"], result["common_bars"]) == (2, 3, 2)
    assert [x["change_pct"] for x in result["ranking"]] == [125, 50]
    assert not _returns(main, [{**peer, "rows": peer["rows"][1:]}], True)["ok"]


def test_dsh_overlay_published_with_matching_text_summary(monkeypatch):
    import asyncio
    import server
    from test_codex_v060 import rows
    published = []

    def fetch(symbol, **kwargs):
        return dict(ok=True, rows=rows(10), symbol=symbol, name=symbol, adjust="none", source="public")

    def publish(chart):
        published.append(chart)
        return ("s" * 32, "fixture")

    monkeypatch.setattr(server, "_resolve_symbol_input", lambda raw: (raw, raw, None))
    monkeypatch.setattr(server, "fetch_candles", fetch)
    monkeypatch.setattr(server, "publish_chart", publish)
    result = asyncio.run(server.analyze_kline("TEST.X", limit=8, compare_symbols=["PEER.X"]))
    assert not result.isError and len(published) == 1
    assert result.structuredContent["comparison_period"]["common_bars"] == 8
    assert "comparison_period" in result.content[0].text
    assert published[0]["chartCommands"][-1]["series"][0]["symbol"] == "PEER.X"


def test_workbuddy_prepared_is_not_waiting_for_render(tmp_path, monkeypatch):
    import asyncio
    import codex_server as server

    store = WorkBuddyStore(tmp_path)
    monkeypatch.setattr(server, "STORE", store)
    monkeypatch.setattr(server, "WORKBUDDY", True)
    state = store.create(payload())
    ref = state.context_ref
    edit = {"kind": "horizontal_line", "action": "create", "price": 110}
    prepared = asyncio.run(server.prepare_chart_edit(ref, 1, state.chart_session, "TEST.X", "preview", edit)).structuredContent
    token = prepared["candidate_chart_session"]
    status = asyncio.run(server.get_chart_edit_status(ref, token, 4500)).structuredContent
    for item in (prepared, status):
        assert item["next_action"] == "apply_chart_edit"
        assert not item["state_commit"] and not item["can_undo"]
        assert item["history_state"] == "unavailable"
    assert state.revision == 1
    store.claim(ref, "wb-preview-switch")
    store.sync_view(ref, {**payload(), "symbol": "OTHER.X", "local_render": True}, app_instance="wb-preview-switch")
    stale = asyncio.run(server.get_chart_edit_status(ref, token)).structuredContent
    assert stale["next_action"] == "get_chart_context"


def test_panel_hint_only_for_requested_workbuddy_opens(monkeypatch):
    import codex_server as server
    monkeypatch.setattr(server, "IS_CLI", False)
    chart = {**payload(), "context_ref": "synthetic", "name": "Test stock"}
    for wb, surface in [(True, "inline"), (True, "panel"), (True, None), (False, "panel")]:
        monkeypatch.setattr(server, "WORKBUDDY", wb)
        result = server.result(chart, "open", chart=True, workbuddy_surface=surface)
        assert result.meta.get("workbuddy") == (
            {"ui": {"launchSurface": surface}} if wb and surface else None
        )
        assert result.meta.get("workbuddy.ai/artifact") == (
            {"title": "Test stock · TEST.X"} if wb and surface else None
        )

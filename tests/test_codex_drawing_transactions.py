from copy import deepcopy
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from codex_runtime.state import CodexChartStore
from codex_runtime.drawing_tasks import draw_many
from tools.lines import LineError
from test_codex_v060 import payload
from test_recent_drawing_candidates import oscillating_rows


def test_codex_batch_undo_redo_preserves_other_data_and_rejects_unconfirmed_history():
    store = CodexChartStore()
    state = store.create(payload())
    original = deepcopy(state.payload)
    def prepare(edit, request):
        return store.prepare(state.context_ref, state.revision, state.chart_session, "TEST.X", request, edit)
    first = prepare({"kind": "drawing_batch", "action": "create", "edits": [
        {"kind": "horizontal_line", "action": "create", "price": 100.0},
        {"kind": "horizontal_line", "action": "create", "price": 110.0}]}, "two")
    assert len(first["object"]["objects"]) == 2
    store.apply(state.context_ref, first["chart_session"])
    after = deepcopy(state.payload)
    edit = {"kind": "drawing_history", "action": "update", "history_session": first["chart_session"], "history_direction": "undo"}
    with pytest.raises(LineError, match="App"):
        prepare(edit, "unconfirmed")
    store.acknowledge(state.context_ref, first["chart_session"], rendered=True)
    undo = prepare(edit, "undo")
    store.apply(state.context_ref, undo["chart_session"])
    assert state.payload["chartCommands"] == original["chartCommands"]
    store.acknowledge(state.context_ref, undo["chart_session"], rendered=True)
    redo = prepare({**edit, "history_direction": "redo"}, "redo")
    store.apply(state.context_ref, redo["chart_session"])
    assert state.payload["chartCommands"] == after["chartCommands"]


def test_codex_multi_tool_task_uses_same_candidates_and_replay_cannot_restore_old_payload():
    store = CodexChartStore()
    value = payload()
    value.update(symbol="600519.XSHG", data_meta={"source": "ftshare"})
    value["chartCommands"][0]["rows"] = oscillating_rows(datetime(2025, 1, 1, 15, tzinfo=ZoneInfo("Asia/Shanghai")), 130)
    state = store.create(value)
    args = (store, state.context_ref, value["symbol"], "combo", [{"tool": "horizontal"}, {"tool": "trend"}])
    result = draw_many(*args)
    assert result["status"] == "applied"
    assert len(result["items"]) == 2
    assert all(item["status"] == "applied" for item in result["items"])
    revision = state.revision
    replay = draw_many(*args)
    assert replay["replayed"] is True
    assert "chart_payload" not in replay
    assert state.revision == revision


def test_codex_box_template_recalculates_three_objects_atomically_and_undoes_them(monkeypatch):
    from test_range_candidates import sideways_rows
    from tools.drawing_templates import template_operation
    import tools.user_state
    monkeypatch.setattr(tools.user_state,'transaction',lambda *args,**kwargs: (_ for _ in ()).throw(AssertionError('Codex must not read a DSH store')))
    recipes={}
    template_operation(recipes,'save',name='box',drawings=[{'tool':'box_levels','color':'warning','lower_color':'success'}])
    for scale in (1,2):
        store=CodexChartStore();value=payload();value.update(symbol='600036.XSHG',data_meta={'source':'ftshare'})
        bars=sideways_rows()
        for i,row in enumerate(bars):
            row['time']=1700000000+i*86400
            for key in ('open','high','low','close'):row[key]*=scale
        value['chartCommands'][0]['rows']=bars
        state=store.create(value)
        result=draw_many(store,state.context_ref,value['symbol'],'box-template',recipes['templates'][0]['drawings'])
        assert result['status']=='applied' and len(result['items'][0]['object_ids'])==3
        inventory=store.context(state.context_ref)['drawings']
        assert len(inventory)==3
        assert sorted(item['price'] for item in inventory if item['kind']=='horizontal_line')==[100*scale,110*scale]
        token=result['candidate_chart_session'];store.acknowledge(state.context_ref,token,rendered=True)
        undo=store.prepare(state.context_ref,state.revision,state.chart_session,value['symbol'],'undo-template',{'kind':'drawing_history','action':'update','history_session':token,'history_direction':'undo'})
        assert undo['object']['resulting_object_count']==0 and undo['object']['affected_object_count']==3
        store.apply(state.context_ref,undo['chart_session'])
        assert not store.context(state.context_ref)['drawings']


@pytest.mark.parametrize("outer", ["create", "delete"])
def test_targeted_batch_delete_is_atomic_and_one_undo_restores_ids(outer):
    store = CodexChartStore()
    state = store.create(payload())

    def prepare(edit, request):
        return store.prepare(state.context_ref, state.revision, state.chart_session, "TEST.X", request, edit)

    def apply(candidate):
        store.apply(state.context_ref, candidate["chart_session"])
        store.acknowledge(state.context_ref, candidate["chart_session"], rendered=True)

    made = prepare({"kind": "drawing_batch", "action": "create", "edits": [
        {"kind": "horizontal_line", "action": "create", "name": n, "price": p}
        for n, p in zip("ABC", (100, 101, 100))]}, "three")
    a, b, c = made["object"]["objects"]
    assert c["warnings"][0]["matching_object_ids"] == [a["id"]]
    assert "warnings" not in a and "warnings" not in b
    apply(made)
    original = deepcopy(state.payload["chartCommands"])
    children = [{"kind": "horizontal_line", "action": "delete", "object_id": o["id"]} for o in (a, c)]
    def batch(items):
        return {"kind": "drawing_batch", "action": outer, "edits": items}
    for second in (children[0], {**children[1], "object_id": "missing"},
                   {**children[1], "kind": "channel"}, {"action": "delete", "kind": "horizontal_line"},
                   {"action": "delete", "kind": "all_drawings"}, {**children[1], "price": 100}):
        with pytest.raises(LineError) as failure:
            prepare(batch([children[0], second]), "invalid")
        if second.get("object_id") == "missing":
            assert failure.value.code == "id_not_found" and "missing" in str(failure.value)
        elif second["kind"] == "channel":
            assert failure.value.code == "drawing_kind_mismatch"
        assert state.payload["chartCommands"] == original and len(state.candidates) == 1
    if outer == "delete":
        with pytest.raises(LineError):
            prepare(batch([children[0], {"kind": "horizontal_line", "action": "create", "price": 12}]), "mixed")
    assert "delete_summary" not in made["object"]
    removed = prepare(batch(children), "remove")
    assert removed["object"]["delete_summary"] == {"matched_count": 2, "not_found_count": 0, "message": "将删除 2 个对象，0 个未找到。尚未应用。"}
    apply(removed)
    assert state.payload["chartCommands"] == [cmd for cmd in original if cmd.get("id") not in (a["id"], c["id"])]
    undo = prepare({"kind": "drawing_history", "action": "update", "history_session": removed["chart_session"],
                    "history_direction": "undo"}, "undo")
    apply(undo)
    assert state.payload["chartCommands"] == original


def test_workbuddy_rejects_late_render_for_an_older_candidate():
    store = CodexChartStore()
    state = store.create(payload())
    def commit(price):
        prepared = store.prepare(state.context_ref, state.revision, state.chart_session, "TEST.X", str(price),
                                 {"kind": "horizontal_line", "action": "create", "price": price})
        token = prepared["candidate_chart_session"]
        store.apply(state.context_ref, token)
        return token
    old = commit(100)
    current = commit(101)
    for token, session in [(old, state.chart_session), (current, "another-view")]:
        with pytest.raises(LineError) as caught:
            store.acknowledge(state.context_ref, token, rendered=True, rendered_revision=state.revision,
                              rendered_session=session)
        assert caught.value.code == "chart_context_revision_conflict"
        assert store.status(state.context_ref, token)["ui_receipt"] == "not_reported"
    receipt = store.acknowledge(state.context_ref, current, rendered=True, rendered_revision=state.revision,
                                rendered_session=state.chart_session)
    assert receipt["history_session"] == current


def test_workbuddy_reconciles_committed_edits_only_and_never_replays_on_status(monkeypatch):
    import asyncio
    import codex_server as server
    store = CodexChartStore()
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    state = store.create(payload())
    ref, start = state.context_ref, state.chart_session

    def action(name, **args):
        result = asyncio.run(server.ft_kline_app_action(name, {"context_ref": ref, **args}, "workbuddy-instance-test"))
        return result.structuredContent

    def pending():
        return action("observe", check_edit=True, session=start)

    candidate = store.prepare(ref, state.revision, start, "TEST.X", "first",
                              {"kind": "horizontal_line", "action": "create", "price": 100})
    token = candidate["candidate_chart_session"]
    assert action("open_panel", chart_session=start, revision=1)["error"] == "chart_app_instance_mismatch"
    assert "chart_payload" not in pending()
    panel = action("open_panel", chart_session=start, revision=1)["chart_payload"]
    assert panel["context_ref"] == ref and panel["revision"] == 1
    assert not any(cmd.get("price") == 100 for cmd in panel["chartCommands"] if cmd["type"] == "DRAW_HORIZONTAL_LINE")
    store.apply(ref, token)
    assert action("open_panel", chart_session=start, revision=1)["error"] == "chart_context_revision_conflict"
    edit = pending()
    assert edit["candidate_chart_session"] == token
    assert edit["chart_payload"]["revision"] == 2
    assert "chart_payload" not in action("observe", check_edit=True, session=state.chart_session)
    assert action("ack_render", candidate_chart_session=token, rendered=True)["ok"] is False
    assert action("ack_render", candidate_chart_session=token, rendered=True, rendered_revision=2,
                  rendered_session=state.chart_session)["ui_receipt"] == "rendered"
    status = asyncio.run(server.get_chart_edit_status(ref, token))
    assert status.structuredContent["history_session"] == token
    assert "chart_payload" not in status.structuredContent
    assert state.revision == 2


def test_workbuddy_panel_task_replay_and_stale_stock_switch(monkeypatch):
    import asyncio
    import codex_server as server
    store = CodexChartStore()
    monkeypatch.setattr(server, "WORKBUDDY", True)
    monkeypatch.setattr(server, "STORE", store)
    a, b = store.create(payload()), store.create(payload())
    initial = a.chart_session
    def action(state, name, **args):
        result = asyncio.run(server.ft_kline_app_action(name, {"context_ref": state.context_ref, **args},
                                                       "app-instance-" + state.context_ref))
        return result.structuredContent
    def switch(view, session, rev):
        return action(a, "sync_chart_view", payload={**view, "local_render": True},
                      base_session=session, base_revision=rev)
    def restore(state):
        return action(state, "observe", panel=True, check_edit=True, session=initial)
    edit = store.prepare(a.context_ref, 1, initial, "TEST.X", "line",
                         {"kind":"horizontal_line", "action":"create", "price":100})
    store.apply(a.context_ref, edit["candidate_chart_session"])
    original = store.chart_payload(a.context_ref)
    pending = store.prepare(a.context_ref, 2, a.chart_session, "TEST.X", "pending",
                            {"kind":"horizontal_line", "action":"create", "price":110})
    assert switch({**payload(), "symbol":"OTHER.X"}, a.chart_session, 2)["revision"] == 3
    with pytest.raises(LineError, match="图表已变化"):
        store.apply(a.context_ref, pending["candidate_chart_session"])
    assert switch(original, original["chart_session"], 2)["error"] == "chart_context_revision_conflict"
    assert store.context(a.context_ref)["drawings"] == []
    snapshot = restore(a)
    assert snapshot["chart_payload"]["symbol"] == "OTHER.X"
    assert [item["symbol"] for item in snapshot["inactive_charts"]] == ["TEST.X"]
    assert snapshot["inactive_charts"][0]["chartCommands"] == original["chartCommands"]
    assert restore(b)["inactive_charts"] == []
    assert switch(snapshot["inactive_charts"][0], a.chart_session, 3)["revision"] == 4
    restored = restore(a)
    assert restored["panel_snapshot"] and restored["chart_payload"]["revision"] == 4
    assert restored["chart_payload"]["chartCommands"] == original["chartCommands"]
    assert "candidate_chart_session" not in restored
    assert len(store.context(a.context_ref)["drawings"]) == 1
    assert store.context(b.context_ref)["drawings"] == []


@pytest.mark.parametrize("workbuddy", [True, False])
def test_panel_launch_is_fresh_and_single_use(monkeypatch, workbuddy):
    import asyncio
    import codex_server as server
    store = CodexChartStore()
    monkeypatch.setattr(server, "WORKBUDDY", workbuddy)
    surface = "FT_KLINE_WORKBUDDY_SURFACE" if workbuddy else "FT_KLINE_CODEX_SURFACE"
    monkeypatch.setattr(server, "STORE", store)
    def new_chart():
        return server._attach_chart({"ok": True, "chart_payload": payload()})
    def mount(chart, session=None):
        args = {"context_ref": chart["context_ref"], "mount_session": session or chart["chart_session"]}
        return asyncio.run(server.ft_kline_app_action("observe", args, "panel-launch-test-instance")).structuredContent
    monkeypatch.delenv(surface, raising=False)
    assert not mount(new_chart()).get("launch_panel")
    monkeypatch.setenv(surface, "panel")
    chart = new_chart()
    assert not mount(chart, "wrong").get("launch_panel")
    assert mount(chart)["launch_panel"]
    if workbuddy:
        assert mount(chart)["launch_panel"]  # First frame can remount before it is visible.
        args = {key: chart[key] for key in ("context_ref", "chart_session", "revision")}
        opened = asyncio.run(server.ft_kline_app_action("open_panel", {**args, "automatic": True}, "panel-launch-test-instance"))
        assert opened.structuredContent["ok"]
        repeated = asyncio.run(server.ft_kline_app_action("open_panel", {**args, "automatic": True}, "panel-launch-test-instance"))
        assert repeated.structuredContent["error"] == "panel_launch_expired"
    assert not mount(chart).get("launch_panel")
    expired = new_chart()
    store._state(expired["context_ref"]).panel_launch_until = -1
    assert not mount(expired).get("launch_panel")
    edited = new_chart()
    store._state(edited["context_ref"]).revision = 2
    assert not mount(edited).get("launch_panel")


def test_display_receipt_tracks_current_view_and_expires(monkeypatch):
    import asyncio
    import codex_server as server
    store = CodexChartStore()
    monkeypatch.setattr(server, "STORE", store)
    opening = server._attach_chart({"ok": True, "chart_payload": payload()}, compact=True)
    assert opening["chart_display"]["rendered"] is None
    ref = opening["context_ref"]
    state = store._state(ref)
    def status():
        reply = asyncio.run(server.get_chart_context(ref, wait_for_stable=False))
        assert not reply.isError
        return reply.structuredContent["chart_display"]
    def observe(owner, **changes):
        report = {"session": state.chart_session, "revision": state.revision, "symbol": state.payload["symbol"],
                  "surface": "fullscreen", "rendered": True, "visible": True, **changes}
        reply = asyncio.run(server.ft_kline_app_action("observe", {"context_ref": ref, "display": report}, owner))
        assert not reply.isError
    panel = "test-fullscreen-renderer"
    inline = "test-inline-renderer"
    observe(panel, session="stale")
    observe(panel, symbol="OTHER.X")
    observe(panel, revision=0)
    observe(panel, rendered=False)
    assert status()["receipt"] == "pending"
    observe(panel, visible=None)
    assert status()["receipt"] == "pending_visibility" and status()["visible"] is None
    observe(panel)
    observe(inline, visible=False, surface="inline")
    display = status()
    assert display["visible"] and display["rendered"] and display["surface"] == "fullscreen"
    observe(panel, visible=False)
    assert status()["visible"] is False
    for owner, (session, rev, seen, surface, visible) in state.display_receipts.items():
        state.display_receipts[owner] = session, rev, seen - 10, surface, visible
    assert status()["receipt"] == "stale" and status()["visible"] is None
    state.revision += 1
    assert status()["rendered"] is None

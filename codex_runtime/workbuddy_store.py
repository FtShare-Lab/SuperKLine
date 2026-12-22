"""Private WorkBuddy chart snapshots. Only the original opaque chart ref can reopen one."""
from __future__ import annotations

from collections import OrderedDict, deque
from contextlib import closing
import hashlib
import json
import re
import secrets
import sqlite3
import time
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .state import ChartState, CodexChartStore, MAX_STATES
from tools.drawing_restore import DRAWING_COMMANDS, restore_drawing_commands
from tools.lines import LineError

MAX_BYTES = 8 * 1024 * 1024
MAX_CHARTS = 64
_FRAME_EVENTS = frozenset({"top", "iframe", "child-frame", "result", "waiting-for-result",
                           "checking", "rehydrated", "current", "unconfirmed",
                           "mount", "pagehide", "pageshow", "hidden", "visible", "manual",
                           "edit_result_received", "edit_observe_received", "edit_draw_begin",
                           "edit_draw_end", "edit_render_deferred", "edit_ack_sent"})
RETENTION = 7 * 86400
_FIELDS = {"symbol", "name", "interval", "interval_value", "adjust", "range_key", "minute_session_count", "display_window",
           "provider", "volume_unit", "chartCommands", "indicators", "indicators_explicit", "data_meta", "dataMeta"}
_PRIVATE = re.compile(r"key|token|secret|session|credential|password|authorization|watchlist|context_ref|url", re.I)


def _clean(value):
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items() if not _PRIVATE.search(k)}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def _view(payload):
    return {k: _clean(v) for k, v in payload.items() if k in _FIELDS}


def _digest(ref):
    return hashlib.sha256(ref.encode()).digest()


def _cipher(ref):
    # The high-entropy chart capability is supplied by the original task.
    # Neither the ref nor the derived encryption key is stored in SQLite.
    return AESGCM(hashlib.sha256(b"superkline/workbuddy/chart/v1\0" + ref.encode()).digest())


def _drawings(view):
    return [cmd for cmd in view["chartCommands"] if cmd.get("type") in DRAWING_COMMANDS]


def _wire_numbers(value):
    # A tab round-trip through JSON.stringify turns e.g. 110.0 into 110.
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _wire_numbers(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_wire_numbers(v) for v in value]
    return value


def _binding(view):
    # Bind the inverse to the exact chart, including source, candles and drawings.
    meta = view.get("data_meta") or view.get("dataMeta") or {}
    identity = [view.get(k) for k in ("symbol", "interval", "interval_value", "adjust", "provider", "volume_unit")]
    identity.extend(meta.get(k) for k in ("source", "provider", "volume_unit", "volume_adjustment",
                                         "price_adjustment", "timestamp_convention"))
    identity.extend(cmd for cmd in view["chartCommands"] if cmd.get("type") == "SET_CANDLES")
    identity.append(_drawings(view))
    return hashlib.sha256(json.dumps(_wire_numbers(identity), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class WorkBuddyStore(CodexChartStore):
    def __init__(self, directory: Path):
        super().__init__()
        # Survive frame teardown, never persist diagnostics with chart data.
        self._traces = OrderedDict()
        self.path = directory / "charts-v1.sqlite3"
        self.disabled = False
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            with closing(self._db()) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS charts (id BLOB PRIMARY KEY, stamp BLOB, saved INTEGER, body BLOB)")
                db.execute("DELETE FROM charts WHERE saved < ?", (int(time.time()) - RETENTION,))
        except (OSError, sqlite3.Error):
            self.disabled = True

    def _trace(self, state):
        key = _digest(state.context_ref)
        trace = self._traces.setdefault(key, {"frames": {}, "events": deque(maxlen=48), "next": 0})
        self._traces.move_to_end(key)
        if len(self._traces) > MAX_CHARTS:
            self._traces.popitem(last=False)
        return trace

    def record_edit_stage(self, state, event):
        self._trace(state)["events"].append({
            "revision": state.revision, "event": event, "at_ms": time.time_ns() // 1_000_000,
        })

    def record_frame(self, state, owner, surface, events):
        if not owner or owner not in state.app_instances or not isinstance(events, list):
            return
        if surface not in ("inline", "fullscreen", "panel"):
            return
        trace = self._trace(state)
        frames = trace["frames"]
        identity = _digest(owner)
        if identity not in frames:
            trace["next"] += 1
            frames[identity] = [trace["next"], 0]
            if len(frames) > 16:
                del frames[next(iter(frames))]
        frame = frames[identity]
        for item in events[-8:]:
            if not isinstance(item, dict):
                continue
            seq, at, event = item.get("seq"), item.get("at"), item.get("event")
            if (type(seq) is not int or not frame[1] < seq < 2**53 or type(at) is not int
                    or not 0 < at < 2**53 or not isinstance(event, str) or event not in _FRAME_EVENTS):
                continue
            frame[1] = seq
            entry = {"frame": frame[0], "surface": surface, "event": event, "at_ms": at}
            revision = item.get("revision")
            if event.startswith("edit_") and type(revision) is int and 0 < revision <= state.revision:
                entry["revision"] = revision
            trace["events"].append(entry)

    def close(self, context_ref, *, app_instance=None):
        state = self._items.get(context_ref)
        if state and app_instance and app_instance in state.app_instances:
            trace = self._traces.get(_digest(context_ref))
            if trace and (frame := trace["frames"].get(_digest(app_instance))):
                trace["events"].append({"frame": frame[0], "event": "close", "at_ms": int(time.time()*1000)})
        super().close(context_ref, app_instance=app_instance)

    def frame_events(self, ref):
        trace = self._traces.get(_digest(ref))
        return list(trace["events"]) if trace else []

    def _db(self):
        return sqlite3.connect(self.path, timeout=2)

    def _save(self, state):
        if self.disabled:
            state.save_failed = True
            return
        try:
            ref = state.context_ref
            content = {"active": _view(state.payload), "tabs": [_view(t) for t in state.inactive_charts.values()],
                       "revision": state.revision}
            symbols = {state.payload.get("symbol"), *state.inactive_charts}
            state.workbuddy_history = {k: v for k, v in state.workbuddy_history.items() if k in symbols}
            content["history"] = {k: _clean(v) for k, v in state.workbuddy_history.items()}
            raw = json.dumps(content, allow_nan=False, separators=(",", ":")).encode()
            if len(raw) > MAX_BYTES:
                content.pop("history")
                raw = json.dumps(content, allow_nan=False, separators=(",", ":")).encode()
            if len(raw) > MAX_BYTES:
                raise ValueError("chart too large")
            stamp, nonce, key = secrets.token_bytes(16), secrets.token_bytes(12), _digest(ref)
            now = int(time.time())
            body = nonce + _cipher(ref).encrypt(nonce, raw, stamp + str(now).encode())
            with closing(self._db()) as db, db:
                if state.disk_stamp is None:
                    db.execute("INSERT INTO charts VALUES(?,?,?,?)", (key, stamp, now, body))
                else:
                    change = db.execute("UPDATE charts SET stamp=?, saved=?, body=? WHERE id=? AND stamp=?",
                                        (stamp, now, body, key, state.disk_stamp))
                    if change.rowcount != 1:
                        self._items.pop(ref, None)
                        raise LineError("chart_context_revision_conflict", "图表已在其他连接更新，请重新读取最新图表。")
                db.execute("DELETE FROM charts WHERE saved < ?", (now - RETENTION,))
                db.execute("DELETE FROM charts WHERE id IN (SELECT id FROM charts ORDER BY saved DESC, rowid DESC LIMIT -1 OFFSET ?)", (MAX_CHARTS,))
            state.disk_stamp = stamp
            state.save_failed = False
        except LineError:
            raise
        except (OSError, sqlite3.Error, ValueError, TypeError, RecursionError):
            state.save_failed = True

    def _restore(self, ref):
        if self.disabled or not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}", ref):
            return
        try:
            with closing(self._db()) as db:
                row = db.execute("SELECT stamp,saved,body FROM charts WHERE id=? AND saved>=? AND length(body)<=?",
                                 (_digest(ref), int(time.time()) - RETENTION, MAX_BYTES + 28)).fetchone()
            if not row:
                return
            stamp, saved, body = row
            record = json.loads(_cipher(ref).decrypt(body[:12], body[12:], stamp + str(saved).encode()))
            # Rotate edit authority. Never restore live candidates, keys, claims or undo tokens.
            state = ChartState(context_ref=ref, chart_session=secrets.token_urlsafe(24),
                               payload=record["active"], revision=record["revision"] + 1,
                               inactive_charts={t["symbol"]: t for t in record["tabs"]})
            for symbol, history in record.get("history", {}).items():
                state.workbuddy_history[symbol] = {**history, "session": secrets.token_urlsafe(24)}
            state.disk_stamp, state.restored_at = stamp, saved
            if len(self._items) >= MAX_STATES:
                self.close(min(self._items.values(), key=lambda s: s.last_access).context_ref)
            self._items[ref] = state
        except (InvalidTag, OSError, sqlite3.Error, ValueError, TypeError, KeyError, RecursionError):
            return

    def _state(self, context_ref, **kwargs):
        self.prune()
        if context_ref not in self._items:
            self._restore(context_ref)
        return super()._state(context_ref, **kwargs)

    def create(self, payload, **kwargs):
        state = super().create(payload, **kwargs)
        self._save(state)
        return state

    def context(self, context_ref, **kwargs):
        data = super().context(context_ref, **kwargs)
        state = self._items[context_ref]
        if state.restored_at:
            data.update(restored_snapshot_at=state.restored_at, data_provenance="workbuddy_local_snapshot")
        if history := self.history_hint(state):
            data["drawing_history"] = history
        if state.save_failed:
            data["snapshot_warning"] = "local_snapshot_unavailable"
        return data

    @staticmethod
    def history_hint(state):
        entry = state.workbuddy_history.get(state.payload.get("symbol"))
        if entry and entry["binding"] == _binding(state.payload):
            return {"history_session": entry["session"], "history_direction": entry["direction"]}

    def _resolve_params(self, state, edit, params):
        if edit.kind == "drawing_history" and edit.history_session not in state.candidates:
            hint = self.history_hint(state)
            if hint and edit.history_session == hint["history_session"] and edit.history_direction == hint["history_direction"]:
                view = state.payload
                entry = state.workbuddy_history[view["symbol"]]
                other = {**view, "chartCommands": [c for c in view["chartCommands"]
                                                   if c.get("type") not in DRAWING_COMMANDS] + entry["target"]}
                before, after = (other, view) if edit.history_direction == "undo" else (view, other)
                restored, obj = restore_drawing_commands(view, before, after, view["interval"], edit.history_direction)
                return {"restored": restored, "object": obj}
        return super()._resolve_params(state, edit, params)

    def acknowledge(self, context_ref, candidate_chart_session, **kwargs):
        state = self._state(context_ref)
        candidate = state.candidates.get(candidate_chart_session)
        already_saved = candidate and candidate.ui_acknowledged
        data = super().acknowledge(context_ref, candidate_chart_session, **kwargs)
        if not already_saved and data["ui_receipt"] == "rendered" and candidate.revision + 1 == state.revision:
            event = candidate.edited_payload.get("drawing_history_event") or {}
            state.workbuddy_history[state.payload["symbol"]] = {
                "session": event.get("session", candidate.token),
                "direction": "redo" if event.get("direction") == "undo" else "undo",
                "binding": _binding(state.payload), "target": _drawings(candidate.parent_payload),
            }
            self._save(state)
        return data

    def _check_version(self, state):
        if state.disk_stamp is None:
            return
        try:
            with closing(self._db()) as db:
                row = db.execute("SELECT stamp FROM charts WHERE id=?", (_digest(state.context_ref),)).fetchone()
        except sqlite3.Error as exc:
            raise LineError("chart_snapshot_unavailable", "暂时无法核对图表版本，请稍后重试。") from exc
        if not row or row[0] != state.disk_stamp:
            self._items.pop(state.context_ref, None)
            raise LineError("chart_context_revision_conflict", "原图已过期或在其他连接更新，请重新读取。")

    def prepare(self, context_ref, *args, **kwargs):
        self._check_version(self._state(context_ref))
        return super().prepare(context_ref, *args, **kwargs)

    def apply(self, context_ref, candidate_chart_session):
        state = self._state(context_ref)
        candidate = state.candidates.get(candidate_chart_session)
        if candidate and candidate.status != "applied":
            self._check_version(state)
        # A busy WorkBuddy task may list the analysis in New Tab without
        # creating any App. Carry that unconsumed launch to its first fresh
        # edit card only. Never relaunch after a renderer has claimed the chart.
        first_card = (state.revision == 1 and state.panel_launch_until > 0 and state.panel_launch_revision == state.revision
                      and not state.app_instances and not state.restored_at and not self.frame_events(context_ref))
        result = super().apply(context_ref, candidate_chart_session)
        if first_card and "chart_payload" in result:
            state.panel_launch_revision = state.revision
            state.panel_launch_until = time.monotonic() + 60
        return result

    def sync_view(self, context_ref, payload, *, app_instance):
        state = self._state(context_ref, app_instance=app_instance)
        self._check_version(state)
        if any(c.status == "applied" and not c.ui_acknowledged and c.revision + 1 == state.revision
               for c in state.candidates.values()):
            raise LineError("chart_render_pending", "请先核对当前绘图回执，再切换视图。")
        return super().sync_view(context_ref, payload, app_instance=app_instance)

    def save_view(self, state):
        self._save(state)

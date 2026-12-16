"""Private WorkBuddy chart snapshots. Only the original opaque chart ref can reopen one."""
from __future__ import annotations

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
from tools.lines import LineError

MAX_BYTES = 8 * 1024 * 1024
MAX_CHARTS = 64
RETENTION = 7 * 86400
_FIELDS = {"symbol", "name", "interval", "interval_value", "adjust", "range_key",
           "chartCommands", "indicators", "indicators_explicit", "data_meta", "dataMeta"}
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


class WorkBuddyStore(CodexChartStore):
    def __init__(self, directory: Path):
        super().__init__()
        self.path = directory / "charts-v1.sqlite3"
        self.disabled = False
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            with closing(self._db()) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS charts (id BLOB PRIMARY KEY, stamp BLOB, saved INTEGER, body BLOB)")
                db.execute("DELETE FROM charts WHERE saved < ?", (int(time.time()) - RETENTION,))
        except (OSError, sqlite3.Error):
            self.disabled = True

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
        if state.save_failed:
            data["snapshot_warning"] = "local_snapshot_unavailable"
        return data

    def acknowledge(self, context_ref, candidate_chart_session, **kwargs):
        state = self._state(context_ref)
        candidate = state.candidates.get(candidate_chart_session)
        already_saved = candidate and candidate.ui_acknowledged
        data = super().acknowledge(context_ref, candidate_chart_session, **kwargs)
        if not already_saved and data["ui_receipt"] == "rendered" and candidate.revision + 1 == state.revision:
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
        return super().apply(context_ref, candidate_chart_session)

    def sync_view(self, context_ref, payload, *, app_instance):
        state = self._state(context_ref, app_instance=app_instance)
        self._check_version(state)
        if any(c.status == "applied" and not c.ui_acknowledged and c.revision + 1 == state.revision
               for c in state.candidates.values()):
            raise LineError("chart_render_pending", "请先核对当前绘图回执，再切换视图。")
        return super().sync_view(context_ref, payload, app_instance=app_instance)

    def save_view(self, state):
        self._save(state)

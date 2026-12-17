"""Bounded text-compatible tool results with short-lived, opaque continuation refs."""
from collections import OrderedDict
from copy import deepcopy
import json
import secrets
from threading import Lock
from time import monotonic

_records = OrderedDict()
_lock = Lock()
_MAX_BYTES = 16 * 1024 * 1024


def json_text(payload):
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def paged_result(payload, *, array_limit=50, array_path=None):
    """Return the same bounded payload to both structured and text-only hosts."""
    paths = []
    def project(value, path=""):
        if isinstance(value, list):
            if array_path is not None and path != array_path:
                return [project(item, f"{path}.{index}") for index, item in enumerate(value)]
            if len(value) > array_limit:
                paths.append({"path": path, "total": len(value), "returned": array_limit})
            return [project(item, f"{path}.{index}") for index, item in enumerate(value[:array_limit])]
        if isinstance(value, dict):
            return {key: project(item, f"{path}.{key}" if path else key) for key, item in value.items()}
        return value
    result = project(payload)
    if len(json_text(result).encode()) > 64 * 1024:
        if array_limit > 1:
            return paged_result(payload, array_limit=max(1, array_limit // 5), array_path=array_path)
        return {"ok": False, "error": "tool_result_too_large", "message": "结果字段过长，请缩短区间或减少请求字段。"}
    if not paths:
        return result
    raw_size = len(json_text(payload).encode())
    if raw_size > _MAX_BYTES:
        return {"ok": False, "error": "tool_result_too_large", "message": "结果超出容量，请缩短区间或减少请求字段。"}
    reference = secrets.token_urlsafe(24)
    now = monotonic()
    with _lock:
        for key in list(_records):
            if now - _records[key][0] > 1800:
                del _records[key]
        while _records and (len(_records) >= 32 or sum(record[2] for record in _records.values()) + raw_size > _MAX_BYTES):
            _records.popitem(last=False)
        _records[reference] = (now, deepcopy(payload), raw_size)
    result["result_pagination"] = {"data_result_ref": reference, "arrays": paths,
                                   "read_tool": "read_data_result", "expires_after_seconds": 1800}
    return result


def read_data_page(data_result_ref, path, *, offset=0, limit=100):
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 200:
        return {"ok": False, "error": "invalid_result_page", "message": "offset 必须非负，limit 必须为 1–200。"}
    with _lock:
        record = _records.get(data_result_ref)
        if not record or monotonic() - record[0] > 1800:
            return {"ok": False, "error": "data_result_expired", "message": "结果引用不存在或已过期，请重新发起原查询；未补取行情。"}
        value = record[1]
        shared = {"shared_success_metadata": deepcopy(value["shared_success_metadata"])} if path == "results" and "shared_success_metadata" in value else {}
        try:
            for key in path.split("."):
                value = value[int(key)] if isinstance(value, list) else value[key]
            if not isinstance(value, list): raise ValueError()
        except (KeyError, IndexError, TypeError, ValueError):
            return {"ok": False, "error": "invalid_result_path", "message": "请使用 result_pagination.arrays 中的数组路径。"}
        items = deepcopy(value[offset:offset + limit])
        total = len(value)
        while len(items) > 1 and len(json_text({"items": items, **shared}).encode()) > 64 * 1024:
            items = items[:max(1, len(items) // 2)]
        if len(json_text({"items": items, **shared}).encode()) > 64 * 1024:
            return {"ok": False, "error": "tool_result_too_large", "message": "该条记录字段过长，请减少原查询字段。"}
    return {"ok": True, "data_result_ref": data_result_ref, "path": path, "offset": offset,
            "returned": len(items), "total": total, "items": items, **shared,
            "has_more": offset + len(items) < total, "next_offset": offset + len(items) if offset + len(items) < total else None}

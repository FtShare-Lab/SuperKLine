"""Named drawing recipes; never transfer prices, dates or result references."""
from copy import deepcopy
from hashlib import sha256
from tools.drawing_requests import DrawingRequest
from tools.lines import LineError


def template_operation(state, action, *, name=None, drawings=None):
    items = state.setdefault("templates", [])
    if action == "list":
        return {"ok": True, "templates": deepcopy(items)}, False
    if not isinstance(name, str) or not name.strip() or len(name) > 48:
        raise LineError("invalid_template_name", "模板名称需要1至48个字符。")
    name = name.strip()
    old = next((item for item in items if item["name"] == name), None)
    if action == "delete":
        if old: items.remove(old)
        return {"ok": True, "removed": old is not None}, old is not None
    if action != "save" or not isinstance(drawings, list) or not 1 <= len(drawings) <= 8:
        raise LineError("invalid_drawing_template", "请提供1至8个绘图规则；不保存绝对坐标。")
    recipes = [DrawingRequest.model_validate(item).model_dump() for item in drawings]
    if sum(3 if item["tool"] == "box_levels" else 1 for item in recipes) > 8:
        raise LineError("template_too_large", "一个模板最多生成8个图形。")
    if not old and len(items) >= 20:
        raise LineError("template_capacity", "最多保存20个模板，请先删除不用的模板。")
    template = {"name": name, "drawings": recipes, "version": 1,
                "id": sha256(name.encode()).hexdigest()[:24], "coordinate_policy": "recalculate_on_target"}
    if old: items.remove(old)
    items.append(template)
    return {"ok": True, "template": deepcopy(template)}, True


def template_drawings(template):
    """Add target object labels without mutating the saved recipe or explicit names."""
    drawings = deepcopy(template["drawings"])
    for index, item in enumerate(drawings, 1):
        index_suffix = f" · {index}" if len(drawings) > 1 else ""
        def label(suffix):
            return template["name"][:48 - len(index_suffix) - len(suffix)] + index_suffix + suffix
        if not (item.get("name") or "").strip():
            item["name"] = label(" · 箱体" if item["tool"] == "box_levels" else "")
        if item["tool"] == "box_levels":
            for side, suffix in (("lower", " · 下沿"), ("upper", " · 上沿")):
                if not (item.get(side + "_name") or "").strip():
                    item[side + "_name"] = label(suffix)
    return drawings

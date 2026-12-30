"""Resolve names separately from explicit instrument identifiers; never pick a fuzzy first hit."""
import re


def is_futures_symbol(symbol):
    """FtShare contract or 9999 continuous series, explicitly exchange-qualified."""
    return re.fullmatch(r"[A-Z]{1,3}\d{4}\.(?:CFFEX|DCE|CZCE|SHFE|INE|GFEX)", symbol) is not None


def explicit_identity_error(raw, canonical):
    if "." not in raw or is_futures_symbol(canonical):
        return None
    if re.fullmatch(r"(?:\d{6}\.(?:XSHG|XSHE|BJSE)|\d{5}\.HK|[A-Z][A-Z0-9._-]{0,20}\.US|100\.(?:HSI|NDX|SPX|DJIA|N225|GDAXI|FTSE|FCHI))", canonical):
        return None
    return {"error": "invalid_symbol", "message": "标的代码或市场后缀无效，请使用完整代码，如 600519.SH、00700.HK、AAPL.US。",
            "requested_symbol": raw, "candidates": []}


def resolve_identity(value, *, search, canonicalize):
    raw = str(value or "").strip()
    if not raw:
        return None, None, {"error": "invalid_symbol", "message": "请输入标的代码或名称。"}
    canonical = canonicalize(raw)
    error = explicit_identity_error(raw, canonical)
    if error:
        return None, None, error
    directory = search(raw, limit=20)
    results = directory.get("results") or []
    exact = [item for item in results if canonicalize(item.get("symbol", "")) == canonical
             or str(item.get("name", "")).casefold() == raw.casefold()]
    if "." not in raw:
        exact += [item for item in results if str(item.get("symbol", "")).split(".")[0].casefold() == raw.casefold()]
    matches = {canonicalize(item["symbol"]): item for item in exact if item.get("symbol")}
    if len(matches) == 1:
        symbol, item = next(iter(matches.items()))
        return symbol, item.get("name") or symbol, None
    # A syntactically valid explicit identifier need not be in a partial local
    # directory. Send exactly that identifier to the provider, never a suggestion.
    if "." in raw:
        return canonical, None, None
    if len(matches) > 1 or len(results) > 1:
        return None, None, {"error": "ambiguous_symbol", "message": "找到多个候选，请选择完整代码后继续；未自动替换标的。",
                            "query": raw, "candidates": list(matches.values())[:8] if matches else results[:8]}
    if len(results) == 1 and not raw.isascii():
        item = results[0]
        return canonicalize(item["symbol"]), item.get("name") or item["symbol"], None
    return None, None, {"error": "symbol_not_found", "message": "未找到明确标的，请选择搜索候选或提供含市场后缀的完整代码。",
                        "query": raw, "candidates": results[:8]}

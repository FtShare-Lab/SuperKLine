from datetime import date
from io import StringIO
import json

import pytest

from scripts import sync_insights as sync


def test_filter_before_sync():
    payload = sync.gateway_csv(StringIO("""day,path,utm_campaign,utm_source,count
2025-03-01,/doc/a,dsh,dsh_kline,2
2025-03-01,/doc/b,dsh,dsh_kline,3
2025-03-01,/api/more?private,dsh,dsh_kline,1
2025-03-01,/mcp,workbuddy,dsh_kline,7
2025-03-01,/mcp,dsh,other,800
2025-03-01,/private,private,dsh_kline,2
2025-03-02,/doc/a,dsh,dsh_kline,1
2025-01-30,/doc/a,dsh,dsh_kline,1
"""), date(2025, 3, 1))
    assert [r["counts"] for r in payload["rows"]] == [{"api": 1, "docs": 5}, {"other": 2}, {"mcp": 7}]
    assert "private" not in json.dumps(payload)


def test_reject_raw_or_redirect(monkeypatch):
    with pytest.raises(ValueError):
        sync.gateway_csv(StringIO("day,path,account"), date.today())
    monkeypatch.setenv("SUPERKLINE_INSIGHTS_URL", "https://test.chatgpt.site.invalid")
    with pytest.raises(ValueError):
        sync.publish({})
    monkeypatch.setenv("SUPERKLINE_METABASE_URL", "http://outside.invalid")
    with pytest.raises(ValueError):
        sync.metabase(1)
    def redirect(url, **kw):
        assert kw["allow_redirects"] is False
        return type("Response", (), {"status_code": 302})
    monkeypatch.setattr(sync.requests, "post", redirect)
    with pytest.raises(ValueError):
        sync.post("https://example.invalid")

"""Operator-only sync for an owner-private Super K-Line dashboard. Dry run by default."""
from __future__ import annotations

import argparse
import csv
import getpass
import io
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.usage_metrics import HOSTS, snapshot  # noqa: E402


def gateway_csv(stream, through: date):
    """Accept a grouped report, discard other products and never forward raw paths."""
    reader = csv.DictReader(stream)
    columns = ("utm_source", "utm_campaign", "path", "day", "count")
    if sorted(reader.fieldnames or []) != sorted(columns):
        raise ValueError("Expected grouped columns " + ", ".join(columns))
    counts = defaultdict(Counter)
    for row in reader:
        if row["utm_source"] != "dsh_kline":
            continue
        if None in row or None in row.values():
            raise ValueError("Malformed report")
        day = date.fromisoformat(row["day"])
        if not through - timedelta(days=29) <= day <= through:
            continue
        channel = row["utm_campaign"]
        host = channel if channel in HOSTS else "unknown"
        path = row["path"].split("?", 1)[0].strip("/").split("/", 1)[0]
        kind = {"doc": "docs", "docs": "docs", "api": "api", "mcp": "mcp"}.get(path, "other")
        if not re.fullmatch("[0-9]{1,9}", row["count"]):
            raise ValueError("Invalid count")
        counts[(day.isoformat(), host)][kind] += int(row["count"])
    return {"source": "gateway", "through": through.isoformat(), "rows": [
        {"day": d, "host": h, "counts": c} for (d, h), c in sorted(counts.items())
    ]}


def usage():
    data = snapshot()
    return {"source": "usage", "through": data["through"], "rows": [
        {k: row[k] for k in ("day", "host", "counts")} for row in data["rows"] if row["counts"]
    ]}


def post(url, **kwargs):
    response = requests.post(url, timeout=(5, 45), allow_redirects=False, **kwargs)
    if response.status_code != 200:
        raise ValueError(f"Request failed (HTTP {response.status_code})")
    return response


def metabase(card):
    # A saved, read-only, grouped question on an internal HTTPS server or SSH tunnel.
    base = os.environ["SUPERKLINE_METABASE_URL"].rstrip("/")
    p = urlsplit(base)
    if (not p.hostname or p.username is not None or p.path or p.query or p.fragment or card < 1
            or not (p.scheme == "https" or (p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost")))):
        raise ValueError("Expected HTTPS or a local tunnel and a positive card ID")
    response = post(f"{base}/api/card/{card}/query/csv", headers={
        "X-API-Key": os.environ["SUPERKLINE_METABASE_KEY"]}, data={"format_rows": "false"})
    return io.StringIO(response.content.decode("utf-8-sig"))


def publish(payload):
    base = os.environ["SUPERKLINE_INSIGHTS_URL"].rstrip("/")
    if not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)*\.chatgpt\.site", base):
        raise ValueError("Expected the private dashboard HTTPS origin")
    token = os.environ.get("SUPERKLINE_INSIGHTS_TOKEN") or getpass.getpass("Sites service token: ")
    if not token:
        raise ValueError("Missing access")
    ack = post(base + "/api/ingest", headers={"OAI-Sites-Authorization": "Bearer " + token},
               json=payload).json()
    expected = {**payload, "rows": len(payload["rows"])}
    if ack != expected:
        raise ValueError("Unconfirmed sync")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--gateway-csv", type=Path)
    src.add_argument("--metabase-card", type=int)
    src.add_argument("--usage", action="store_true")
    parser.add_argument("--through", type=date.fromisoformat, help="Last covered day, YYYY-MM-DD")
    parser.add_argument("--publish", action="store_true", help="Replace one source on the private dashboard")
    args = parser.parse_args()
    if args.usage:
        payload = usage()
    elif args.through is None:
        parser.error("Gateway imports require --through")
    else:
        with (args.gateway_csv.open(encoding="utf-8-sig", newline="") if args.gateway_csv
              else metabase(args.metabase_card)) as stream:
            payload = gateway_csv(stream, args.through)
    if not payload["rows"]:
        raise ValueError("No matching data, keeping previous snapshot")
    print(payload["source"], payload["through"], len(payload["rows"]), "daily host rows")
    if args.publish:
        publish(payload)
        print("Sync confirmed")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, requests.RequestException, csv.Error) as exc:
        sys.exit(f"Sync not confirmed ({type(exc).__name__}). Check configuration, format and permissions.")

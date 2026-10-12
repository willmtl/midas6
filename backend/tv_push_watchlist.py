#!/usr/bin/env python
"""Push a generated watchlist file to the authenticated TradingView account (custom symbol list).

Idempotent by name: deletes any existing custom list with the same name, then creates fresh.
Stdlib-only (urllib) so it runs in the celery worker without extra deps. Needs TV_SESSION
(+ TV_SIGNATURE) in the env — the logged-in TradingView `sessionid` cookie.

  python tv_push_watchlist.py /app/.data/served/sortino_watchlist.txt "Sortino 4-bar (auto)"
"""
import json
import os
import sys
import urllib.request

FILE = sys.argv[1] if len(sys.argv) > 1 else "/app/.data/served/sortino_watchlist.txt"
NAME = sys.argv[2] if len(sys.argv) > 2 else "Sortino 4-bar (auto)"
SESSION = os.environ.get("TV_SESSION")
SIGN = os.environ.get("TV_SIGNATURE", "")
if not SESSION:
    print("tv_push_watchlist: no TV_SESSION set — skipping push")
    sys.exit(0)  # soft-skip so the nightly task still counts as success

COOKIE = f"sessionid={SESSION}" + (f"; sessionid_sign={SIGN}" if SIGN else "")
BASE = "https://www.tradingview.com"


def req(path, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "Cookie": COOKIE, "Content-Type": "application/json", "Accept": "application/json",
        "Origin": BASE, "Referer": BASE + "/", "User-Agent": "Mozilla/5.0",
    })
    with urllib.request.urlopen(r, timeout=60) as resp:
        return resp.status, resp.read().decode()


def main():
    with open(FILE, encoding="utf-8") as f:
        raw = f.read().strip()
    symbols = [s.strip() for s in raw.split(",") if s.strip()]
    n_syms = len([s for s in symbols if not s.startswith("###")])

    _, body = req("/api/v1/symbols_list/all/")
    for lst in [x for x in json.loads(body) if x.get("name") == NAME]:
        try:
            st, _ = req(f"/api/v1/symbols_list/custom/{lst['id']}/", "DELETE")
            print(f"deleted old '{NAME}' id={lst['id']} -> {st}")
        except Exception as e:
            print(f"delete warn: {e}")

    st, body = req("/api/v1/symbols_list/custom/", "POST", {"name": NAME, "symbols": symbols})
    if 200 <= st < 300:
        j = json.loads(body)
        print(f"PUSHED '{j['name']}' id={j['id']} {n_syms} symbols (+section headers)")
        return 0
    print(f"push failed status={st}: {body[:400]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())

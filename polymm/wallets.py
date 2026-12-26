"""Who wins on the up/down markets: per-wallet PnL from public trades over recent closed windows, and how the
winners trade (seconds before the end, price paid, size).

    python3 wallets.py [hours=24] [assets=btc,eth] > report.md
shortcut: the trades API shows each fill from one wallet's side; whether makers appear is not documented.
"""
import collections
import json
import statistics
import sys
import time

from feeds import DURS, GAMMA
from feeds import _get as _get1

TRADES = "https://data-api.polymarket.com/v2/trades?limit=500&condition="


def _get(url):
    for i in range(5):
        try:
            return _get1(url)
        except OSError:
            if i == 4:
                raise
            time.sleep(2 ** i)


def trades(cid):
    out, cur = [], ""
    while True:
        d = _get(TRADES + cid + (f"&cursor={cur}" if cur else ""))
        out += d["data"]
        if not d["pagination"]["has_more"]:
            return out
        cur = d["pagination"]["next_cursor"]


def windows(hours, assets):
    now = int(time.time())
    for a in assets:
        for dur, sec in DURS.items():
            for start in range((now - hours * 3600) // sec * sec, now - sec - 120, sec):
                ev = _get(f"{GAMMA}{a}-updown-{dur}-{start}")
                if not ev:
                    continue
                m = ev[0]["markets"][0]
                prices = [float(p) for p in json.loads(m.get("outcomePrices") or "[]")]
                if m.get("closed") and sorted(prices) == [0.0, 1.0]:
                    yield {"asset": a, "dur": dur, "end": start + sec, "cid": m["conditionId"], "pay": prices}


def main(hours=24, assets=("btc", "eth")):
    w = collections.defaultdict(lambda: {"pnl": 0.0, "win": collections.Counter(), "fills": []})
    n = 0
    for win in windows(hours, assets):
        n += 1
        per = collections.defaultdict(float)
        for t in trades(win["cid"]):
            sgn = 1 if t["side"] == "BUY" else -1
            per[t["proxy_wallet"]] += sgn * t["size"] * (win["pay"][t["outcome_index"]] - t["price"])
            w[t["proxy_wallet"]]["fills"].append((win["end"] - t["timestamp"], t["price"], t["size"], t["side"], win["dur"]))
        for k, v in per.items():
            w[k]["pnl"] += v
            w[k]["win"][v > 0] += 1
    rank = sorted(w.items(), key=lambda kv: -kv[1]["pnl"])
    print(f"# Wallets on {','.join(assets)} up/down, last {hours} h, {n} windows, {len(w)} wallets\n")
    print("| wallet | PnL | windows won/played | fills | median s before end | share of fills in last 60 s | median price | median size |")
    print("|---|---|---|---|---|---|---|---|")
    for k, v in rank[:15] + [("...", None)] + rank[-5:]:
        if v is None:
            print("| ... |||||||")
            continue
        f = v["fills"]
        print(f"| {k[:10]} | ${v['pnl']:+,.0f} | {v['win'][True]}/{sum(v['win'].values())} | {len(f)} | "
              f"{statistics.median(x[0] for x in f):.0f} | {sum(x[0] <= 60 for x in f) / len(f):.0%} | "
              f"{statistics.median(x[1] for x in f):.3f} | {statistics.median(x[2] for x in f):.0f} |")
    pos = [v["pnl"] for v in w.values()]
    print(f"\nAll wallets: {sum(p > 0 for p in pos)} positive of {len(pos)}; total ${sum(pos):+,.0f} "
          f"(trades only, fees not included); top 10 = ${sum(v['pnl'] for _, v in rank[:10]):+,.0f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 24, tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("btc", "eth"))

"""Reverse-engineers one wallet: lines its fills up with our recording (book, trade prints, Binance fair value).

    python3 copycat.py <wallet> data/2026-12-25.jsonl.gz > report.md
Per fill, in Up-token terms: maker or taker (from the recorded trade print, else from the book), price against our
fair value, spread, seconds before the end, and the Up mid 5/30/60 s later.
shortcut: the trades API has 1 s timestamps; fills are matched to prints on second (+-1), price and token.
"""
import calendar
import collections
import os
import statistics
import sys

from backtest import _q, rows
from mm import Book, Spot, fair_up
from wallets import _get


def wallet_fills(wallet, t0, t1):
    out, cur = [], ""
    while True:
        d = _get(f"https://data-api.polymarket.com/v2/trades?limit=500&user={wallet}" + (f"&cursor={cur}" if cur else ""))
        out += [x for x in d["data"] if t0 <= x["timestamp"] < t1]
        if not d["pagination"]["has_more"] or not d["data"] or d["data"][-1]["timestamp"] < t0:
            return out
        cur = d["pagination"]["next_cursor"]


def replay(path, fills):
    tok, books, spot, mids, prints, res = {}, collections.defaultdict(Book), {}, collections.defaultdict(dict), \
        collections.defaultdict(list), {}
    by_sec = collections.defaultdict(list)
    for f in fills:
        by_sec[f["timestamp"]].append(f)
    secs, i, out = sorted(by_sec), 0, []
    for t, src, p in rows([path]):
        while i < len(secs) and secs[i] <= t // 1000:  # state at the start of the fill's second
            for f in by_sec[secs[i]]:
                if f["token_id"] in tok:
                    out.append(snap(f, tok[f["token_id"]], books, spot, secs[i]))
            i += 1
        if src == "mk":
            tok[p["up"]], tok[p["down"]] = (p, True), (p, False)
        elif src == "bn":
            spot.setdefault(p[0][:-4], Spot(300.0)).update(t, (p[1] + p[2]) / 2)
        elif src in ("bk", "pc", "tr"):
            b = books[p[0]]
            if src == "bk":
                b.snapshot(p[1], p[2])
            elif src == "pc":
                b.update(p[1])
            else:
                prints[(p[0], int(p[4]) // 1000)].append((round(p[1], 4), p[3]))
            if (m := b.mid()) is not None:
                mids[p[0]][t // 1000] = m
        elif src == "res":
            res[p["slug"]] = p["up_won"]
    return out, mids, prints, res


def snap(f, tm, books, spot, sec):
    meta, is_up = tm
    px, side = (f["price"], f["side"]) if is_up else (round(1 - f["price"], 4), "SELL" if f["side"] == "BUY" else "BUY")
    b, s = books[meta["up"]], spot.get(meta["asset"])
    fv = fair_up(s, meta["start"], meta["end"], sec) if s and sec >= meta["start"] else None
    return {"sec": sec, "up": meta["up"], "slug": meta["slug"], "asset": meta["asset"], "dur": meta["dur"],
            "tau": meta["end"] - sec, "px": px, "side": side, "size": f["size"], "fv": fv,
            "bid": b.best_bid(), "ask": b.best_ask()}


def classify(r, prints):
    """Taker if a recorded print at our price has this wallet's side as the taker side."""
    for d in (0, -1, 1):
        for px, taker in prints.get((r["up"], r["sec"] + d), []):
            if px == round(r["px"], 4):
                return "taker" if taker == r["side"] else "maker"
    if r["bid"] is None or r["ask"] is None:
        return "?"
    if r["side"] == "BUY":
        return "taker*" if r["px"] >= r["ask"] else "maker*" if r["px"] <= r["bid"] else "inside*"
    return "taker*" if r["px"] <= r["bid"] else "maker*" if r["px"] >= r["ask"] else "inside*"


def table(rs, key, name):
    lines = [f"| {name} | fills | shares | median edge vs our fv | median spread | median 30 s markout | $ at 30 s |",
             "|---|---|---|---|---|---|---|"]
    for k in sorted({key(r) for r in rs}, key=str):
        g = [r for r in rs if key(r) == k]
        e = [r["edge"] for r in g if r["edge"] is not None]
        sp = [r["ask"] - r["bid"] for r in g if r["bid"] is not None and r["ask"] is not None]
        mo = [(r["mo30"], r["size"]) for r in g if r["mo30"] is not None]
        lines.append(f"| {k} | {len(g)} | {sum(r['size'] for r in g):.0f} | {_q(e, .5) if e else 0:+.4f} | "
                     f"{_q(sp, .5) if sp else 0:.3f} | {_q([m for m, _ in mo], .5) if mo else 0:+.4f} | ${sum(m * s for m, s in mo):+.0f} |")
    return lines


def main(wallet, path):
    day = os.path.basename(path)[:10]
    t0 = calendar.timegm(tuple(map(int, day.split("-"))) + (0, 0, 0))
    fills = wallet_fills(wallet, t0, t0 + 86400)
    rs, mids, prints, res = replay(path, fills)
    for r in rs:
        sgn = 1 if r["side"] == "BUY" else -1
        r["kind"] = classify(r, prints)
        r["edge"] = sgn * (r["fv"] - r["px"]) if r["fv"] is not None else None
        for h in (5, 30, 60):
            md = mids[r["up"]]
            later = next((md[s] for s in range(r["sec"] + h, r["sec"] + h + 5) if s in md), None)
            r[f"mo{h}"] = sgn * (later - r["px"]) if later is not None else None
    print(f"# {wallet[:10]} on {day}: {len(fills)} fills from the API, {len(rs)} matched to recorded markets\n")
    print(f"Assets: {dict(collections.Counter(r['asset'] + '-' + r['dur'] for r in rs))}\n")
    print("## Maker or taker (* = from the book, no matching print)\n")
    print("\n".join(table(rs, lambda r: r["kind"], "kind")))
    print("\n## By seconds before the end\n")
    print("\n".join(table(rs, lambda r: next(b for b in (30, 60, 120, 300, 600, 900) if r["tau"] <= b), "tau <=")))
    print("\n## By our fair value at the fill\n")
    print("\n".join(table(rs, lambda r: None if r["fv"] is None else round(min(r["fv"], .99), 1), "fv")))
    win = collections.defaultdict(lambda: [0.0, 0.0])  # slug -> [net Up shares, cash]
    for r in rs:
        sgn = 1 if r["side"] == "BUY" else -1
        win[r["slug"]][0] += sgn * r["size"]
        win[r["slug"]][1] -= sgn * r["size"] * r["px"]
    done = [(s, v, res[s]) for s, v in win.items() if s in res]
    pnl = [v[1] + v[0] * (1.0 if up else 0.0) for s, v, up in done]
    right = sum((v[0] > 0) == up for s, v, up in done if abs(v[0]) > 1)
    flat = sum(abs(v[0]) <= 1 for s, v, up in done)
    print(f"\n## Windows ({len(done)} resolved)\n")
    print(f"- PnL (trades only, no fees): total ${sum(pnl):+,.0f}, median ${statistics.median(pnl):+.2f}, "
          f"positive {sum(p > 0 for p in pnl)}/{len(pnl)}" if pnl else "- none")
    print(f"- net position at the end on the winning side in {right}/{len(done) - flat} windows; flat in {flat}")
    gross = [sum(r["size"] for r in rs if r["slug"] == s) for s, _, _ in done]
    if gross:
        print(f"- median shares traded per window {statistics.median(gross):.0f}, median |net| at the end "
              f"{statistics.median(abs(v[0]) for _, v, _ in done):.0f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

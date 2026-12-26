"""Replays recorded days through the engine with queue-aware paper fills and prints a markdown report.

    python3 backtest.py data/2026-12-24.jsonl.gz [...] [--assets btc] [--half_spread 0.02 ...]
Every Params field is a flag. Splits follow the repo rule: medians, tails and halves, never the mean alone.
"""
import argparse
import dataclasses
import gzip
import heapq
import json
import statistics

from mm import Engine, Params, SimExchange


def rows(paths):
    for path in paths:
        f = gzip.open(path, "rt")
        try:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:  # partial last line of a file still being written
                    pass
        except EOFError:
            pass


def replay(paths, prm, assets=None):
    """Runs the engine; Binance events are moved bn_lead_ms earlier with a reorder heap."""
    eng = Engine(prm, SimExchange(prm.lat_ms))
    if prm.oracle_s:
        for path in paths:
            with gzip.open(path, "rt") as f:
                try:
                    for line in f:
                        if '"res"' in line and (r := json.loads(line))[1] == "res":
                            eng.oracle[r[2]["slug"]] = r[2]["up_won"]
                except (EOFError, ValueError):  # file still being written
                    pass
    keep = lambda src, p: assets is None or (src == "mk" and p["asset"] in assets) or (
        src in ("bn", "bf") and p[0][:-4] in assets) or src not in ("mk", "bn", "bf")
    heap, seq, lead = [], 0, prm.bn_lead_ms
    for t, src, p in rows(paths):
        if not keep(src, p):
            continue
        heapq.heappush(heap, (t - lead if src in ("bn", "bf") else t, seq, src, p))
        seq += 1
        while heap and heap[0][0] <= t - lead:
            tt, _, s, q = heapq.heappop(heap)
            eng.on(tt, s, q)
    while heap:
        tt, _, s, q = heapq.heappop(heap)
        eng.on(tt, s, q)
    eng.finish()
    return eng


def markouts(eng, horizons=(5, 30, 60)):
    """Per fill: price move in our favour per share h seconds later (Up mid), None if no mid by then."""
    mids = {m.meta["up"]: m.mids for m in eng.mk.values()}
    for f in eng.fills:
        sgn, sec, md = (1 if f["side"] == "BUY" else -1), f["t"] // 1000, mids[f["up"]]
        for h in horizons:
            mid = next((md[s] for s in range(sec + h, sec + h - 10, -1) if s in md), None)
            f[f"mo{h}"] = None if mid is None else sgn * (mid - f["px"])
        f["edge"] = None if f["fv"] is None else sgn * (f["fv"] - f["px"])


def _q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")


def _split(fills, key, buckets):
    lines = ["| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |", "|---|---|---|---|---|---|"]
    for name, test in buckets:
        g = [f for f in fills if test(f[key])]
        mo = [f["mo30"] for f in g if f["mo30"] is not None]
        ed = [f["edge"] for f in g if f["edge"] is not None]
        usd = sum(f["mo30"] * f["size"] for f in g if f["mo30"] is not None)
        lines.append(f"| {name} | {len(g)} | {sum(f['size'] for f in g):.0f} | {_q(ed, .5):+.4f} | {_q(mo, .5):+.4f} | {usd:+.2f} |")
    return lines


def report(eng, prm):
    markouts(eng)
    w, fl = eng.windows, eng.fills
    out = ["# polymm backtest", "", "Params: " + ", ".join(f"{k}={v}" for k, v in dataclasses.asdict(prm).items()), ""]
    if not w:
        return "\n".join(out + ["No settled windows."])
    pnl = sorted(x["pnl"] for x in w)
    tot = sum(pnl)
    top = sorted(pnl, reverse=True)[:max(1, len(pnl) // 20)]
    out += ["## Windows", f"- settled: {len(w)} ({sum(x['how'] == 'official' for x in w)} on official resolution)",
            f"- total PnL ${tot:+.2f}; median window ${_q(pnl, .5):+.2f}; p10 ${_q(pnl, .1):+.2f}; p90 ${_q(pnl, .9):+.2f}",
            f"- windows positive: {sum(p > 0 for p in pnl) / len(pnl):.0%}; best 5% of windows = ${sum(top):+.2f} of the total",
            f"- total without the best 5%: ${tot - sum(top):+.2f}"]
    w = sorted(w, key=lambda x: x["start"])
    h = len(w) // 2
    for name, g in (("first half", w[:h]), ("second half", w[h:])):
        if g:
            out.append(f"- {name}: {len(g)} windows, total ${sum(x['pnl'] for x in g):+.2f}, median ${statistics.median(x['pnl'] for x in g):+.2f}")
    out += ["", "| market | windows | total | median | positive |", "|---|---|---|---|---|"]
    for key in sorted({(x["asset"], x["dur"]) for x in w}):
        g = [x["pnl"] for x in w if (x["asset"], x["dur"]) == key]
        out.append(f"| {key[0]} {key[1]} | {len(g)} | {sum(g):+.2f} | {statistics.median(g):+.2f} | {sum(p > 0 for p in g) / len(g):.0%} |")
    chk = [x for x in w if x["how"] == "official" and x.get("bn_up") is not None]
    if chk:
        out.append(f"\nBinance-TWAP stand-in matches the official outcome in {sum(x['bn_up'] == x['payout'] for x in chk)}/{len(chk)} windows.")
    out += ["", "## Fills", f"- {len(fl)} fills, {sum(f['size'] for f in fl):.0f} shares"]
    for hz in (5, 30, 60):
        mo = [f[f"mo{hz}"] for f in fl if f[f"mo{hz}"] is not None]
        if mo:
            out.append(f"- markout {hz} s per share: median {_q(mo, .5):+.4f}, p10 {_q(mo, .1):+.4f}, p90 {_q(mo, .9):+.4f}, "
                       f"against us {sum(x < 0 for x in mo) / len(mo):.0%}")
    if fl:
        out += ["", "By queue ahead when we joined (shares):", ""] + _split(fl, "ahead0", [
            ("0", lambda v: v == 0), ("1-500", lambda v: 0 < v <= 500), ("500-2000", lambda v: 500 < v <= 2000),
            ("> 2000", lambda v: v > 2000)])
        out += ["", "By time to expiry (s):", ""] + _split(fl, "tau", [
            ("> 600", lambda v: v > 600), ("120-600", lambda v: 120 < v <= 600), ("30-120", lambda v: 30 < v <= 120),
            ("< 30", lambda v: v <= 30)])
    return "\n".join(out)


def params_from(args):
    return Params(**{f.name: getattr(args, f.name) for f in dataclasses.fields(Params)})


def add_param_flags(ap):
    for f in dataclasses.fields(Params):
        ap.add_argument("--" + f.name, type=type(f.default), default=f.default)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--assets")
    add_param_flags(ap)
    a = ap.parse_args()
    prm = params_from(a)
    print(report(replay(a.files, prm, a.assets and set(a.assets.split(","))), prm))

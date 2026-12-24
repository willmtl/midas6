#!/usr/bin/env python3
"""Entry-gate test on the CURRENT flagship trace (flagship_history.json): skip a pick when, at the buy date,
its own RSI(14) < 50 and/or close < its N-day moving average (prompted by MUX, Sep-2026: RSI<50, below MA, -12%).
Gated picks are DROPPED and the rest re-weighted (cash, or SPY, if nothing is left) — post-hoc, no replacement
by the next-cheapest name (that needs the engine).
Stdlib only: python3 -I flagship_entry_gate.py <studies_dir> <closes.csv: ticker,date,close daily>
"""
import os
import json, sys, csv, math, bisect, statistics as st
from collections import defaultdict
from pathlib import Path

STUDIES, CLOSES = Path(sys.argv[1]), sys.argv[2]


def indicators(closes):
    """Per date: (rsi14 Wilder, close/ma50, close/ma200)."""
    out, avg_up, avg_dn = {}, None, None
    for i, (d, c) in enumerate(closes):
        if i:
            ch = c - closes[i - 1][1]; up, dn = max(ch, 0.0), max(-ch, 0.0)
            if i <= 14:
                avg_up = (avg_up or 0) + up / 14; avg_dn = (avg_dn or 0) + dn / 14
            else:
                avg_up = (avg_up * 13 + up) / 14; avg_dn = (avg_dn * 13 + dn) / 14
        rsi = None if i < 14 else (100.0 if avg_dn == 0 else 100 - 100 / (1 + avg_up / avg_dn))
        ma = lambda n: c / (sum(x for _, x in closes[i - n + 1:i + 1]) / n) if i >= n - 1 else None
        out[d] = (rsi, ma(50), ma(200))
    return out


def perf(r):
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x; pk = max(pk, eq); dd = min(dd, eq / pk - 1)
    sd = st.pstdev(r)
    return dict(total=round((eq - 1) * 100, 1), cagr=round((eq ** (12 / len(r)) - 1) * 100, 1),
                sharpe=round(st.mean(r) / sd * math.sqrt(12), 2) if sd else 0.0, dd=round(dd * 100, 1),
                worst_month=round(min(r) * 100, 1))


def main():
    px = defaultdict(list)
    for t, d, c in csv.reader(open(CLOSES)):
        px[t].append((d, float(c)))
    ind = {t: indicators(v) for t, v in px.items()}
    dates = {t: [d for d, _ in v] for t, v in px.items()}

    def at(t, d):                                    # last close ON/BEFORE the rebalance date (no look-ahead)
        if t not in dates:
            return (None, None, None)
        i = bisect.bisect_right(dates[t], d) - 1
        return ind[t][dates[t][i]] if i >= 0 else (None, None, None)

    M = [m for m in json.load(open(STUDIES / "flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    weak = lambda rsi, r: rsi is not None and r is not None and rsi < 50 and r < 1   # unknown -> keep
    gates = {
        "rsi<50 AND <ma50": lambda i: weak(i[0], i[1]),
        "rsi<50 AND <ma200": lambda i: weak(i[0], i[2]),
        "rsi<50": lambda i: i[0] is not None and i[0] < 50,
        "<ma50": lambda i: i[1] is not None and i[1] < 1,
        "<ma200": lambda i: i[2] is not None and i[2] < 1,
    }
    series = defaultdict(list); diag = {g: dict(kept=[], gated=[]) for g in gates}; spy = []
    for m in M:
        P = [(x, at(x["ticker"], m["date"])) for x in m["picks"] if x.get("ret") is not None]
        series["baseline"].append(m["basket_ret"]); spy.append(m["spy_ret"])
        for g, f in gates.items():
            keep = [(x, i) for x, i in P if not f(i)]
            for x, i in P:
                diag[g]["gated" if f(i) else "kept"].append(x["ret"])
            w = sum(x["weight"] for x, _ in keep)
            r = sum(x["weight"] * x["ret"] for x, _ in keep) / w if w else None
            series[g + " | cash"].append(r if r is not None else 0.0)
            series[g + " | spy"].append(r if r is not None else m["spy_ret"])
            # gated pick keeps its slot but holds SPY (no re-weighting -> no extra concentration)
            wa = sum(x["weight"] for x, _ in P)
            series[g + " | slot->spy"].append(sum(x["weight"] * (m["spy_ret"] if f(i) else x["ret"]) for x, i in P) / wa
                                              if wa else 0.0)
    res = {k: perf(v) for k, v in series.items()}
    res["SPY"] = perf(spy)
    d = {g: dict(kept_n=len(v["kept"]), kept_avg=round(st.mean(v["kept"]) * 100, 2),
                 gated_n=len(v["gated"]), gated_avg=round(st.mean(v["gated"]) * 100, 2) if v["gated"] else None,
                 gated_win=round(100 * sum(x > 0 for x in v["gated"]) / len(v["gated"])) if v["gated"] else None)
         for g, v in diag.items()}
    mux = at("MUX", "2026-09-30")
    payload = dict(window=f"{M[0]['date']}..{M[-1]['ndate']}", months=len(M), results=res, pick_diag=d,
                   mux_2026_09_30=dict(rsi14=round(mux[0], 1), px_ma50=round(mux[1], 3), px_ma200=round(mux[2], 3)))
    _dst = STUDIES / "flagship_entry_gate.json"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text(json.dumps(payload, indent=2))
    os.replace(_tmp, _dst)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()

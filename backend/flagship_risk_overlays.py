#!/usr/bin/env python3
"""Re-test two risk overlays on the CURRENT flagship trace (flagship_history.json, adaptive config):
  liq_half     macro net-liquidity (WALCL - RRP - TGA, 3mo change) not rising at PRIOR month-end -> half exposure
               (same signal/lag as macro_liquidity_study.py, which ran on the older engine; cash earns 0).
  thin_spy50   months with <=2 picks -> 50% basket + 50% SPY (the Oct-2026 single-MUX month motivated this).
  thin1_spy50  same, only single-pick months.
  both         liq_half then thin_spy50.
Stdlib only (FRED CSVs over HTTP) so it runs anywhere: python3 -I flagship_risk_overlays.py [studies_dir]
shortcut: FRED current vintage, not point-in-time (data revisions = mild look-ahead, same as the original study).
"""
import os
import json, sys, csv, io, math, statistics as st, urllib.request
from pathlib import Path

STUDIES = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / ".data" / "studies")


def fred_month_end(sid):
    raw = urllib.request.urlopen(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=60).read().decode()
    out = {}
    for row in csv.reader(io.StringIO(raw)):
        if row[0][:1].isdigit() and row[1] not in ("", "."):
            out[row[0][:7]] = float(row[1])        # rows are date-sorted: last value of each month wins
    return out


def perf(r, spy):
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x; pk = max(pk, eq); dd = min(dd, eq / pk - 1)
    sp = math.prod(1 + x for x in spy)
    yrs = len(r) / 12
    return dict(total=round((eq - 1) * 100, 1), cagr=round((eq ** (1 / yrs) - 1) * 100, 1),
                vs_spy=round((eq - sp) * 100, 1), sharpe=round(st.mean(r) / st.stdev(r) * math.sqrt(12), 2),
                dd=round(dd * 100, 1), worst_month=round(min(r) * 100, 1), months=len(r))


def main():
    M = [m for m in json.load(open(STUDIES / "flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    walcl, rrp, tga = (fred_month_end(s) for s in ("WALCL", "RRPONTSYD", "WTREGEN"))
    keys = sorted(walcl)
    net, r_last, t_last = {}, 0.0, 0.0
    for k in keys:                                  # all $M (RRP is $B); ffill missing RRP/TGA like the original
        r_last, t_last = rrp.get(k, r_last), tga.get(k, t_last)
        net[k] = walcl[k] - r_last * 1000.0 - t_last
    up = {k: net[k] - net[keys[i - 3]] > 0 for i, k in enumerate(keys) if i >= 3}

    def prior(ym):                                  # signal at the month-end BEFORE the rebalance date (no look-ahead)
        y, m = int(ym[:4]), int(ym[5:7]) - 1
        return up.get(f"{y - (m == 0)}-{(m or 12):02d}")

    base, spy, liq, thin, thin1, both, n_half, n_thin = [], [], [], [], [], [], 0, 0
    for m in M:
        b, s, ym, n = m["basket_ret"], m["spy_ret"], m["date"][:7], len(m["picks"])
        e = 0.5 if prior(ym) is False else 1.0
        t = 0.5 * b + 0.5 * s if n <= 2 else b
        n_half += e < 1; n_thin += n <= 2
        base.append(b); spy.append(s); liq.append(e * b); thin.append(t)
        thin1.append(0.5 * b + 0.5 * s if n == 1 else b); both.append(0.5 * t if e < 1 else t)

    split = len(M) // 2
    i_oct = next((i for i, m in enumerate(M) if m["date"].startswith("2026-09")), None)   # Oct-2026 hold = 2026-09 label
    res = {}
    for name, r in (("baseline", base), ("liq_half", liq), ("thin_spy50", thin), ("thin1_spy50", thin1), ("both", both)):
        res[name] = dict(full=perf(r, spy), h1=perf(r[:split], spy[:split]), h2=perf(r[split:], spy[split:]),
                         oct_2026=round(r[i_oct] * 100, 1) if i_oct is not None else None)
    payload = dict(window=f"{M[0]['date']}..{M[-1]['ndate']}", months=len(M), liq_half_months=n_half,
                   thin_months=n_thin, spy=perf(spy, spy), results=res)
    _dst = STUDIES / "flagship_risk_overlays.json"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text(json.dumps(payload, indent=2))
    os.replace(_tmp, _dst)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()

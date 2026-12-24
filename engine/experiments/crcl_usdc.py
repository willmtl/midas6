"""CRCL x USDC supply: is the crcl_three lead (hold CRCL while USDC supply grew over 28 days) real?

DefiLlama stamps a row d with the snapshot at ~00:00 UTC of d (today's row appears right after midnight UTC), so a
decision at the close of session t-1 that uses rows <= t-1 is ~20 hours stale: lag 1 is already tradable.
Checks: each on/off spell; window x lag grid; USDT and total stablecoin supply as controls (crypto liquidity, not
Circle); USDC market share; CRCL's own price trend as the alternative filter; weekly lead-lag; other names.

  deck-stack exec backend -- python -u -m engine.experiments.crcl_usdc
"""
import glob
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import engine.data as D
from engine.experiments.crcl_three import crcl, coin, btc, r, summ, OOS

tot = lambda y: (1 + y).prod() - 1
u = pd.read_csv(sorted(glob.glob("engine/.cache/usdc_supply_*.csv"))[-1], index_col=0, parse_dates=True).usdc
sc = pd.read_csv(sorted(glob.glob("engine/.cache/stablecoin_supply_*.csv"))[-1], index_col=0, parse_dates=True)
series = {"USDC": u, "USDT": sc.usdt.dropna(), "total": sc.total, "USDC share": (u / sc.total).dropna(),
          "non-USDC": (sc.total - u).dropna()}


def switch(sig, idx, lag=1):
    return sig.reindex(idx, method="ffill").shift(lag).fillna(False).astype(bool)


def run(rr, on):
    return rr * on - on.astype(int).diff().abs().fillna(0) * 5e-4


def spells():
    on = switch(u.pct_change(28) > 0, r.index)
    g = (on != on.shift()).cumsum()
    rows = [dict(state="on" if on[x.index[0]] else "off", start=x.index[0].date(), end=x.index[-1].date(), days=len(x),
                 crcl=tot(x), usdc28_at_start=u.pct_change(28).reindex(x.index, method="ffill").iloc[0])
            for _, x in r.groupby(g)]
    t = pd.DataFrame(rows)
    print("==== on/off spells, USDC 28d > 0 lag 1 (crcl = CRCL return over the spell)")
    print(t.round(3).to_string(index=False))
    for s in ("on", "off"):
        x = t[t.state == s]
        print(f"  {s}: {len(x)} spells, {x.days.sum()} days, compounded {tot(x.crcl):+.2f}, median spell {x.crcl.median():+.3f},"
              f" spells up {(x.crcl > 0).mean():.2f}; without its best spell {tot(x.crcl.drop(x.crcl.idxmax())):+.2f}")


def grid():
    rows = []
    for name, s in series.items():
        for k in (7, 14, 21, 28, 42, 56, 90):
            row = dict(signal=name, k=k)
            for lag in (1, 2, 3, 5):
                x = run(r, switch(s.pct_change(k) > 0, r.index, lag))
                row[f"lag{lag}"] = tot(x)
            x = run(r, switch(s.pct_change(k) > 0, r.index))
            row |= dict(IS=tot(x[x.index < OOS]), OOS=tot(x[x.index >= OOS]), days_in=(x != 0).mean())
            rows.append(row)
    print(f"\n==== window x lag (CRCL hold {tot(r):+.3f}, IS {tot(r[r.index < OOS]):+.3f}, OOS {tot(r[r.index >= OOS]):+.3f})")
    print(pd.DataFrame(rows).round(3).to_string(index=False))


def trend():
    c = crcl.adj_close
    rows = [summ(r, "CRCL hold"), summ(run(r, switch(u.pct_change(28) > 0, r.index)), "USDC 28d > 0")]
    for n in (10, 20, 50):
        own = switch(c > c.rolling(n).mean(), r.index, 1)
        rows.append(summ(run(r, own), f"CRCL > its {n}d MA"))
        rows.append(summ(run(r, own & switch(u.pct_change(28) > 0, r.index)), f"CRCL > {n}d MA and USDC 28d > 0"))
    for k in (20, 28):
        rows.append(summ(run(r, switch(c.pct_change(k) > 0, r.index, 1)), f"CRCL {k}d mom > 0"))
    print("\n==== USDC rule vs CRCL's own trend")
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    on_u, on_t = switch(u.pct_change(28) > 0, r.index), switch(c > c.rolling(20).mean(), r.index, 1)
    print(f"  agreement USDC 28d vs CRCL > 20d MA: {(on_u == on_t).mean():.2f}")


def leadlag():
    w = pd.DataFrame({"crcl": crcl.adj_close.resample("W-FRI").last().pct_change(),
                      "usdc": u.resample("W-FRI").last().pct_change(),
                      "usdt": sc.usdt.resample("W-FRI").last().pct_change()}).dropna()
    w = w[w.index >= "2025-06-13"]
    print(f"\n==== weekly lead-lag ({len(w)} weeks): corr(crcl_t, x_(t+j)); j < 0 = supply leads CRCL")
    print(pd.DataFrame({j: [w.crcl.corr(w[x].shift(-j)) for x in ("usdc", "usdt")] for j in range(-4, 5)},
                       index=["usdc", "usdt"]).round(2).to_string())


def other_names():
    rows = []
    for tk, start in (("COIN", "2021-04-14"), ("HOOD", "2021-07-29"), ("MSTR", "2021-01-01"), ("X:BTCUSD", "2021-01-01")):
        b = D.bars(tk, start); rr = b.adj_close.pct_change().dropna()
        rr = rr[rr.index >= start]
        for k in (28, 56):
            x = run(rr, switch(u.pct_change(k) > 0, rr.index))
            rows.append(dict(tk=tk, k=k, rule=tot(x), hold=tot(rr), **{f"y{y}": tot(x[x.index.year == y]) - tot(rr[rr.index.year == y])
                                                                         for y in range(2021, 2027)},
                             since_crcl_ipo=tot(x[x.index >= "2025-06-06"]) - tot(rr[rr.index >= "2025-06-06"])))
    print("\n==== same rule on other names (yNNNN and since_crcl_ipo = rule minus hold)")
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    spells(); grid(); trend(); leadlag(); other_names()

"""Final QQQ wheel vs its own daily QQQ exposure: each day the benchmark holds QQQ worth the wheel's prior-close dollar
delta (shares + short option delta from the day's surface, mid IV) and the rest of the wheel's equity in T-bills.
Wheel - benchmark = what the option positions added beyond the exposure they carried (after spreads, mid fills).
Benchmark on the raw close (the wheel gets no dividends) and on the adjusted close (dividends in).
  deck-stack exec backend -- python -m engine.experiments.wheel_delta_bench"""
import dataclasses
import inspect

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

SRC = inspect.getsource(WH.wheel).replace("        eq[d] = cash", "        att.setdefault('pos', {})[d] = (sh, dict(short) if short else None)\n        eq[d] = cash")
assert "att.setdefault('pos'" in SRC
exec(SRC, WH.__dict__)


def stats(r):
    e = (1 + r).cumprod()
    return dict(cagr=e.iloc[-1] ** (252 / len(r)) - 1, sharpe=r.mean() / r.std() * 252 ** .5, max_dd=(e / e.cummax() - 1).min())


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
    t = bt.t["QQQ"]; S = t.close
    dd = {}
    for d, (sh, short) in e.attrs["pos"].items():
        x = sh * S[d]
        if short:
            s = t.surface(d, short["right"], bt.rate[d])
            m = s[(s.strike == short["strike"]) & (s.expiration == short["expiration"])] if s is not None else []
            if len(m) and np.isfinite(m.delta.iloc[0]):
                dl = m.delta.iloc[0]
            else:                                    # no quote: in the money ~ full delta, else 0
                dl = (-1.0 if S[d] < short["strike"] else 0.0) if short["right"] == "P" else (1.0 if S[d] > short["strike"] else 0.0)
            x -= dl * 100 * short["n"] * S[d]
        dd[d] = x
    dd = pd.Series(dd)
    w = (dd / e).shift(1)                            # prior-close dollar delta / equity
    rw = e.pct_change()
    rf = pd.Series(bt.rate).reindex(e.index).fillna(0) / 252
    out = {}
    for name, px in (("raw close", S), ("adj close", t.ind.adj)):
        rq = px.reindex(e.index).pct_change()
        rb = w * rq + (1 - w) * rf
        out[f"bench {name}"] = rb
    out["wheel"] = rw
    df = pd.DataFrame(out).dropna()
    print(f"mean exposure {w.mean():.2f} (median {w.median():.2f}, p10 {w.quantile(.1):.2f}, p90 {w.quantile(.9):.2f})")
    for h, (a, b) in {"all": ("2020", "2026"), **WH.HALVES}.items():
        print(h)
        for c in df:
            s = stats(df.loc[a:b, c]); print(f"  {c:18s} cagr {s['cagr']*100:6.2f} sharpe {s['sharpe']:.2f} dd {s['max_dd']*100:6.2f}")
        for c in ("bench raw close", "bench adj close"):
            x = df.loc[a:b, "wheel"] - df.loc[a:b, c]
            print(f"  wheel - {c}: {x.mean()*252*100:+.2f}%/yr, t {x.mean()/x.std()*len(x)**.5:.2f}")
    print(f"bench turnover {w.diff().abs().sum() / (len(w) / 252):.1f}x equity/yr (1 bp a side costs {w.diff().abs().sum() / (len(w) / 252):.2f} bp/yr x 1)")
    # by year
    x = df["wheel"] - df["bench raw close"]
    print("by year (wheel - bench raw, %):", (x.groupby(x.index.year).sum() * 100).round(1).to_dict())
    # by state: shares held vs cash/put
    held = pd.Series({d: p[0] > 0 for d, p in e.attrs["pos"].items()}).astype(float).shift(1).reindex(x.index).fillna(0).astype(bool)
    for k, v in (("put/cash days", ~held), ("share days", held)):
        y = x[v]; print(f"  {k}: n {len(y)}, {y.mean()*252*100:+.2f}%/yr, t {y.mean()/y.std()*len(y)**.5:.2f}")


if __name__ == "__main__":
    main()

"""Aggregate insider sentiment (Lakonishok-Lee 2001, Seyhun) timing the flagship's leverage. At each formation date:
ratio = distinct open-market buyer filings / (buyer + seller filings), Form 4 codes P and S, filed in the prior 90 days.
Leverage HI when the ratio is above its expanding median (12+ months of history), else 1.0; borrow FIN/yr on the extra.
Benchmark: constant leverage with the same mean. Rule fixed before looking; 2017-2020 in sample, 2021+ the check.
  deck-stack exec backend -- python -m engine.experiments.insider_agg_lev"""
import json
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.insider_cluster import quarter

HI, FIN = 1.5, 0.06


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    base = pd.Series({pd.Timestamp(m["date"]): m["basket_ret"] for m in M})
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    f = pd.concat([pd.concat([quarter(q, c) for q in qs]).assign(buy=c == "P") for c in ("P", "S")])
    f["filed"] = pd.to_datetime(f.filed)
    f = f[(f.value > 0) & f.filed.notna()]
    ratio = pd.Series({d: f[(f.filed < d) & (f.filed >= d - pd.Timedelta(days=90))].buy.mean() for d in base.index})
    med = ratio.expanding(12).median().shift()            # medians of earlier months only
    on = (ratio > med) & med.notna()
    lev = on.map({True: HI, False: 1.0})
    r = lev * base - (lev - 1) * FIN / 12
    print(ratio.groupby(ratio.index.year).mean().round(3).to_dict())
    for per, sl in (("2017-2020", slice("2017-01-01", "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        x, b, L = r[sl], base[sl], lev[sl].mean()
        c = L * b - (L - 1) * FIN / 12
        hi, lo = b[on[sl]], b[~on[sl]]
        print(f"{per}: lev on {on[sl].mean():.0%} of months, basket when on {hi.mean():+.2%} vs off {lo.mean():+.2%}"
              f" (t {(hi.mean() - lo.mean()) / (hi.var() / len(hi) + lo.var() / len(lo)) ** .5:.2f})")
        for name, y in (("timed", x), (f"const {L:.2f}x", c), ("1x", b)):
            s = stats((1 + y).cumprod())
            print(f"   {name:11} CAGR {s['cagr']:+.1%} Sharpe {y.mean() / y.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")


if __name__ == "__main__":
    main()

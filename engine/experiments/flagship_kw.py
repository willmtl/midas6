"""Flagship picks vs headline themes (news_spike KW + KW2 on Polygon titles naming the pick, 30 days up to formation).
Per theme: pick excess over the month basket, 2021-07..2023 t-stat; themes with 5+ hits and t < -1.5 veto (slot holds
SPY), t > 1.5 tilt 2x (same exposure); 2024+ checks.
  deck-stack exec backend -- python -m engine.experiments.flagship_kw"""
import pandas as pd
from engine.metrics import stats
from engine.experiments.flagship_wiki import picks
from engine.experiments.news_sent import month
from engine.experiments.news_spike import KW, KW2


def main():
    p, M = picks()
    p = p[p.date >= "2021-07"].copy()
    n = pd.concat([month(str(m)) for m in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")], ignore_index=True)
    n = n[n.ticker.isin(set(p.ticker))]
    n["d"] = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    g = dict(tuple(n.groupby("ticker")))
    def hits(r):
        x = g.get(r.ticker)
        d = pd.Timestamp(r.date) + pd.Timedelta(hours=16)
        x = x[(x.d > d - pd.Timedelta(days=30)) & (x.d <= d)] if x is not None else None
        return {k for k, rx in {**KW, **KW2}.items() if x is not None and x.title.str.contains(rx, case=False, regex=True, na=False).any()}
    p["th"] = [hits(r) for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    rows, veto, good = [], set(), set()
    for k in {**KW, **KW2}:
        h = p.th.apply(lambda s: k in s)
        i, o = p[h & (p.date < "2024")].ex, p[h & (p.date >= "2024")].ex
        t = i.mean() / (i.std() / len(i) ** .5) if len(i) > 1 else float("nan")
        rows.append(dict(theme=k, n_is=len(i), ex_is=i.mean(), t_is=t, n_oos=len(o), ex_oos=o.mean()))
        if len(i) >= 5 and t < -1.5: veto.add(k)
        if len(i) >= 5 and t > 1.5: good.add(k)
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    spy = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
    base = base[base.index >= "2021-07"]
    bad, gd = p.th.apply(lambda s: bool(s & veto)), p.th.apply(lambda s: bool(s & good))
    v = base + p[bad].assign(d=lambda x: x.w * (x.date.map(spy).astype(float) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    w2 = p.w * (1 + gd) / (p.w * (1 + gd)).groupby(p.date).transform("sum") * p.groupby("date").w.transform("sum")
    tilt = base + ((w2 - p.w) * p.ret).groupby(p.date).sum().reindex(base.index).fillna(0)
    print(f"veto {sorted(veto)}, tilt {sorted(good)}")
    for name, sl in (("2021-07..2023", slice(None, "2023-12-31")), ("2024+", slice("2024-01-01", None))):
        for nm, r in (("baseline", base[sl]), ("veto", v[sl]), ("tilt", tilt[sl])):
            r = r.set_axis(pd.to_datetime(r.index))   # base 1.0 a month before the first return: keep month one
            s = stats(pd.concat([pd.Series(1.0, [r.index[0] - pd.DateOffset(months=1)]), (1 + r).cumprod()]))
            print(f"{name} {nm:8} CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")


if __name__ == "__main__":
    main()

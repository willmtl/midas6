"""Insider selling as a flagship veto: a pick where SELLERS+ distinct insiders sold on the open market (Form 4 code S)
for MINSOLD+ in total in the 90 days up to its formation date (filed before it: Form 4s dated that day often land
after its close) is swapped for SPY for that month, as in flagship_8k. Rule fixed before looking; per-pick excess over the month basket by sold / not sold,
2016-2020 vs 2021+. Then, from 2023-04 (Form 4 10b5-1 box), the same rule counting only discretionary sales (no
10b5-1 plan): 2023-04..2024 in sample, 2025+ the check. `tilt`: picks with any open-market insider buy (code P) in the
90 days to formation get double weight, month exposure unchanged; 2016-2020 vs 2021+.
  deck-stack exec backend -- python -m engine.experiments.insider_sell_veto"""
import json
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.insider_cluster import quarter

SELLERS, MINSOLD = 2, 1e6


def eq(y):   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
    return pd.concat([pd.Series(1.0, [y.index[0] - pd.DateOffset(months=1)]), (1 + y).cumprod()])


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    p = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    p["w"] = p.w / p.groupby("date").w.transform("sum") * p.expo       # weights are relative
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    s = pd.concat([quarter(q, "S") for q in qs])
    s["filed"] = pd.to_datetime(s.filed)                  # empty (future) quarters leave it object
    s = s[(s.value > 0) & s.filed.notna() & s.ticker.isin(set(p.ticker))]
    print("10b5-1 flag by year:", s.groupby([s.filed.dt.year, s.plan.astype(str)]).size().unstack().to_dict("index"))
    def sold(r, s=s):
        d = pd.Timestamp(r.date)
        x = s[(s.ticker == r.ticker) & (s.filed < d) & (s.filed >= d - pd.Timedelta(days=90))]
        return x.owner.nunique() >= SELLERS and x.value.sum() >= MINSOLD
    p["bad"] = [sold(r) for r in p.itertuples()]
    p["disc"] = [sold(r, s[s.plan == False]) for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    for name, x in (("2016-2020", p[p.date < "2021"]), ("2021+", p[p.date >= "2021"])):
        h = x.ex[x.bad]
        print(f"{name}: picks {len(x)}, sold {len(h)}, excess sold {h.mean():+.2%} (t {h.mean() / (h.std() / len(h) ** .5):.2f}) vs rest {x.ex[~x.bad].mean():+.2%}")
    spy = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
    veto = base + p[p.bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    for name, r in (("baseline", base), ("veto", veto)):
        for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
            x = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(eq(x))
            print(f"{name:8} {per:9} CAGR {st['cagr']:+.1%} Sharpe {x.mean() / x.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")

    per = (("2023-04..2024", slice("2023-04-01", "2024-12-31")), ("2025+", slice("2025-01-01", None)))
    for col in ("bad", "disc"):
        report(p, base, spy, col, per)



def report(p, base, spy, col, periods):
    x = p[p.date >= periods[0][1].start]
    for per, sl in periods:
        y = x[(x.date >= sl.start) & (x.date <= (sl.stop or "9999"))]
        h = y.ex[y[col]]
        print(f"{col} {per}: picks {len(y)}, flagged {len(h)}, excess {h.mean():+.2%} (t {h.mean() / (h.std() / max(len(h), 1) ** .5):.2f}) vs rest {y.ex[~y[col]].mean():+.2%}")
        veto = base + p[p[col]].assign(d=lambda z: z.w * (z.date.map(spy) - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
        for name, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(eq(z))
            print(f"   {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")


def tilt():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    p = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    p["w"] = p.w / p.groupby("date").w.transform("sum") * p.expo
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    b = pd.concat([quarter(q) for q in qs])
    b["filed"] = pd.to_datetime(b.filed)
    b = b[(b.value > 0) & b.filed.notna() & b.ticker.isin(set(p.ticker))]
    p["buy"] = [((b.ticker == r.ticker) & (b.filed < pd.Timestamp(r.date)) & (b.filed >= pd.Timestamp(r.date) - pd.Timedelta(days=90))).any() for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    w2 = p.w * (1 + p.buy)
    p["w2"] = w2 / w2.groupby(p.date).transform("sum") * p.expo
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
    tl = base + ((p.w2 - p.w) * p.ret).groupby(p.date).sum().reindex(base.index).fillna(0)
    for per, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        x = p[(p.date >= (sl.start or "")) & (p.date <= (sl.stop or "9999"))]
        h = x.ex[x.buy]
        print(f"{per}: picks {len(x)}, insider-bought {len(h)}, excess {h.mean():+.2%} (t {h.mean() / (h.std() / max(len(h), 1) ** .5):.2f})")
        for name, r in (("baseline", base), ("tilt", tl)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(eq(z))
            print(f"   {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")


if __name__ == "__main__":
    import sys
    tilt() if "tilt" in sys.argv else main()

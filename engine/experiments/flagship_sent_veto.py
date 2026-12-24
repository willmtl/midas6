"""Flagship picks vs Polygon news sentiment (news_sent.month, 2021-06+) in the 30 days up to the formation date:
net = #positive - #negative insights naming the pick. Veto = pick holds SPY in its slot when net <= -N. N (1/2/3,
or share negative >= 50%) picked on 2021-07..2023 Sharpe; 2024+ is the check. Then leverage 1/1.5/2 (6%/yr borrow).
  deck-stack exec backend -- python -m engine.experiments.flagship_sent_veto"""
import json
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.news_sent import month


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2021-07"]
    p = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    p["w"] = p.w / p.groupby("date").w.transform("sum") * p.expo
    n = pd.concat([month(str(q)) for q in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")])
    n = n[n.ticker.isin(set(p.ticker))]
    n["t"] = pd.to_datetime(n.t, utc=True).dt.tz_localize(None)
    def agg(r):
        d = pd.Timestamp(r.date)
        x = n[(n.ticker == r.ticker) & (n.t > d - pd.Timedelta(days=30)) & (n.t <= d)]
        return pd.Series(dict(pos=(x.sent == "positive").sum(), neg=(x.sent == "negative").sum(), arts=len(x)))
    p[["pos", "neg", "arts"]] = p.apply(agg, axis=1)
    p["net"] = p.pos - p.neg
    print("picks with any rated article, by year:", p.assign(y=p.date.str[:4], a=p.pos + p.neg > 0).groupby("y").a.agg(["sum", "size"]).to_dict("index"))
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    spy = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
    rules = {"net<=-1": p.net <= -1, "net<=-2": p.net <= -2, "net<=-3": p.net <= -3, "neg>=50%": p.neg >= (p.pos + p.neg).clip(lower=1) * .5}
    def run(r, lv=1.0):
        r = lv * r - (lv - 1) * .06 / 12
        e = (1 + r).cumprod()   # base 1.0 before the first month (stats() would drop month 1 and its drawdown)
        cagr, dd = e.iloc[-1] ** (12 / len(r)) - 1, (e / e.cummax().clip(lower=1) - 1).min()
        return f"CAGR {cagr:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {dd:+.1%}"
    for name, bad in rules.items():
        v = base + p[bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
        print(f"{name:9} vetoed {int(bad.sum())} picks, excess {p.ex[bad].mean():+.2%} t {p.ex[bad].mean() / p.ex[bad].std() * bad.sum() ** .5:+.2f} | dates {sorted(p.date[bad].unique())} | IS {run(v[:'2023-12-31'])} | OOS {run(v['2024-01':])}")
    print(f"baseline  IS {run(base[:'2023-12-31'])} | OOS {run(base['2024-01':])}")
    # news volume (article count, all years): month-relative tercile; the veto side (most- or least-covered third)
    # and leverage are picked on 2021-07..2023, 2024+ is the check
    p["q"] = (p.groupby("date").arts.rank(pct=True) * 3 - 1e-9).astype(int).clip(0, 2)   # single-pick months land in 2
    print("excess by article-count tercile (0 = fewest), IS / OOS:")
    print(p.groupby([p.date >= "2024", "q"]).ex.agg(["mean", "size"]).unstack(0).to_string(float_format=lambda v: f"{v:+.3f}"))
    isx = p[p.date < "2024"].groupby("q").ex.mean()
    bad = p.q == isx.idxmin()
    v = base + p[bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"veto tercile {isx.idxmin()} (IS-worst) | IS {run(v[:'2023-12-31'])} | OOS {run(v['2024-01':])}")
    for lv in (1.5, 2.0):
        print(f"baseline {lv}x OOS {run(base['2024-01':], lv)}")


if __name__ == "__main__":
    main()

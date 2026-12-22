"""Market-wide news volume as flagship leverage gauge: Polygon article count in the month before formation (news_sent.
month, distinct articles), vs its trailing 6-month median. Rules (calm = below median -> lev H, else 1x; and the
reverse), H in 1.5/2, borrow 6%/yr; picked on 2021-07..2023 Sharpe, 2024+ checks, vs constant leverage at the same mean.
  deck-stack exec backend -- python -m engine.experiments.flagship_newsvol"""
import pandas as pd
from engine.metrics import stats
from engine.experiments.flagship_wiki import picks
from engine.experiments.news_sent import month


def main():
    _, M = picks()
    base = pd.Series({m["date"]: m["basket_ret"] for m in M})
    base.index = pd.to_datetime(base.index)
    ND = {pd.Timestamp(m["date"]): pd.Timestamp(m["ndate"]) for m in M}
    n = pd.Series({pd.Period(m, "M"): month(m)[["t", "title"]].drop_duplicates().shape[0]
                   for m in map(str, pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M"))})
    # formation at month end d: last complete month is d's month itself (picks at the close), use it
    a = n.reindex(base.index.to_period("M")).values
    a = pd.Series(a, index=base.index).dropna()
    calm = a < a.rolling(6, min_periods=6).median().shift()
    rows = []
    for rule in ("calm", "busy"):
        for H in (1.5, 2.0):
            on = calm if rule == "calm" else ~calm & a.rolling(6, min_periods=6).median().shift().notna()
            lv = 1 + (H - 1) * on.astype(float)
            for nm, l in ((f"{rule} {H}x", lv), (f"const {lv.mean():.2f}", lv * 0 + lv.mean())):
                r = (l * base - (l - 1) * .06 / 12).dropna()
                rr = r.set_axis(r.index.map(ND))   # realised at ndate; windows by realisation date
                for per, sl in (("IS", slice("2021-07", "2023-12")), ("OOS", slice("2024-01", None))):
                    x = rr[sl]   # equity from the prior close (formation date of the first month, base 1.0)
                    s = stats(pd.concat([pd.Series([1.0], [r.index[rr.index.get_loc(x.index[0])]]), (1 + x).cumprod()]))
                    rows.append(dict(rule=nm, per=per, cagr=s["cagr"], sh=x.mean() / x.std() * 12 ** .5, dd=s["max_dd"]))
    print(pd.DataFrame(rows).pivot(index="rule", columns="per").to_string(float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()

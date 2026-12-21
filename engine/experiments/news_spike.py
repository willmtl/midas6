"""News-attention spikes: a ticker-day whose Polygon article count (news_sent.month, 2021-06+) is >= 5 and >= MULT x its
trailing 60-day daily average (zeros counted). Entry at the open of the first session after the day, insider_cluster
K-slot book and costs, long and short, all vs small ($1-10M dollar volume) x hold 5/21/63 x MULT 3/10; chosen on
2021-07..2023, 2024+ is the check (no borrow fee).
`news_spike kw`: instead of spikes, an article naming <= 2 tickers whose title matches a pre-set keyword theme (KW).
  deck-stack exec backend -- python -m engine.experiments.news_spike"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine.metrics import stats
from engine.experiments import insider_cluster as ic
from engine.experiments.gap_news import panel
from engine.experiments.news_sent import month


KW = {"guidance up": r"rais\w* (?:\w+ )?(?:guidance|outlook|forecast)", "buyback": r"buyback|repurchase", "fda": r"FDA approv",
      "upgrade": r"upgrade", "downgrade": r"downgrade", "contract": r"(?:wins|awarded|secures) .*contract",
      "offering": r"public offering|priced .*offering", "probe": r"investigation|lawsuit|probe|subpoena",
      "guidance cut": r"(?:cuts|lowers|slashes) (?:\w+ )?(?:guidance|outlook|forecast)"}
KW2 = {"short seller": r"short.seller|short report|Hindenburg|Muddy Waters|Citron|Spruce Point|Grizzly Research|Culper|Kerrisdale|Wolfpack|Blue Orca|Fuzzy Panda|Iceberg Research|Viceroy|Gotham City|Scorpion Capital",
       "ceo exit": r"CEO (?:to )?(?:resign|step|depart|exit)|CEO .*steps down", "takeover": r"to be acquired|agrees to be bought|takeover bid|buyout offer|explor\w* (?:a )?sale",
       "ai deal": r"partner\w* with (?:Nvidia|OpenAI|Microsoft|Google|Amazon|Meta)|AI (?:partnership|deal|agreement)"}   # round 2: `news_spike kw2`


def main(kw=False):
    with cf.ThreadPoolExecutor(4) as ex:
        n = pd.concat(ex.map(month, [str(q) for q in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")]))
    n = n[n.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    n["d"] = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
    c = n.groupby(["ticker", "d"]).size().unstack(0).fillna(0)
    c = c.reindex(pd.date_range(c.index.min(), c.index.max())).fillna(0)
    avg = c.shift().rolling(60, min_periods=60).mean()
    p = panel("2021-05-01")
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    rows = []
    if kw:
        few = n.groupby(["t", "title"]).ticker.transform("size") <= 2
    for mult in ((KW2 if kw == "kw2" else KW) if kw else (3, 10)):
        if kw:
            e = n[few & n.title.str.contains({**KW, **KW2}[mult], case=False, regex=True, na=False)][["d", "ticker"]].drop_duplicates()
            e.columns = ["filed", "ticker"]
        else:
            e = ((c >= 5) & (c >= mult * avg.clip(lower=1e-9))).stack()
            e = e[e].reset_index()
            e.columns = ["filed", "ticker", "_"]
        e = e.sort_values("filed")
        e = e[e.groupby("ticker").filed.diff().dt.days.fillna(999) > 30]      # one per ticker per month
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
        e["open"], e["prev"], e["dvol"] = (px[col].reindex(k).values for col in ("open", "prev", "dvol"))
        e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open"])
        for size, hi in (("all", np.inf), ("small", 1e7)):
            y = e[e.dvol <= hi]
            for side in (1, -1):
                ic.COST = abs(ic.COST) * side
                for hold in (5, 21, 63):
                    r = side * ic.book(y, hold, sess, cl, op)
                    # OOS levels from the 2023 close so stats() (base = first level) keeps the first 2024 return
                    a_, b_ = stats((1 + r["2021-07-01":"2023-12-31"]).cumprod()), stats((1 + r.iloc[len(r[:"2023-12-31"]) - 1:]).cumprod())
                    rows.append(dict(mult=mult, size=size, side=side, hold=hold, n=len(y), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                                     oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    t = pd.DataFrame(rows)
    if kw:
        print(t.sort_values("is_sh", ascending=False).groupby("mult").head(1).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    print(t.sort_values("is_sh", ascending=False).head(8).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    spy = cl["SPY"].pct_change().fillna(0)
    m = stats((1 + spy.iloc[len(spy[:"2023-12-31"]) - 1:]).cumprod())
    print(f"SPY 2024+: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}")


if __name__ == "__main__":
    import sys
    main(sys.argv[-1] if sys.argv[-1].startswith("kw") else False)

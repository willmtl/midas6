"""News attention / sentiment inside the flagship's monthly picks (flagship_history.json, copied into data.ROOT/studies;
Polygon ticker news 2021-06+, cached by news_sent.month). Per pick: articles naming it and net insight sentiment
(#positive - #negative) in the 30 days up to the formation date. Does either sort pick returns within the month
(excess over the month's equal-weight basket)?
  deck-stack exec backend -- python -m engine.experiments.flagship_news_tilt"""
import glob, json
import pandas as pd
from engine import data


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2021-07-31"]
    rows = [dict(date=pd.Timestamp(m["date"]), ticker=x["ticker"], ret=x["ret"], w=x["weight"], basket=m["basket_ret"], spy=m["spy_ret"])
            for m in M for x in m["picks"] if x.get("ret") is not None]
    p = pd.DataFrame(rows)
    n = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(data.ROOT / "news_tk_*.parquet")))])
    n = n[n.ticker.isin(set(p.ticker))].assign(t=lambda x: pd.to_datetime(x.t.str[:10]), s=lambda x: x.sent.map({"positive": 1, "negative": -1}).fillna(0))
    def feat(r):
        x = n[(n.ticker == r.ticker) & (n.t <= r.date) & (n.t > r.date - pd.Timedelta(days=30))]
        return len(x), x.s.sum(), (x.s < 0).sum()
    p[["arts", "net", "neg"]] = [feat(r) for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    print(f"{len(p)} picks in {p.date.nunique()} months, {(p.arts > 0).mean():.0%} with news; median articles {p.arts.median():.0f}")
    for f in ("arts", "net", "neg"):
        q = p.groupby("date")[f].transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=False) if len(v) >= 3 else 1)
        g = p.groupby(q).ex.agg(["mean", "size", "sem"])
        print(f"{f:5} tercile mean excess vs month basket:", {int(k): f"{v:+.2%} t {v / e:+.1f} (n={s:.0f})" for k, (v, s, e) in g.iterrows()})


if __name__ == "__main__":
    main()

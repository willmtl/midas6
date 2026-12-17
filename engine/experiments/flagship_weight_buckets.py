"""Do higher-weighted flagship picks earn more? Pick month return vs relative weight (weight x picks in month), and an equal-weight book."""
import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], spy=m["spy_ret"]) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum")
q["n"] = q.groupby("date").w.transform("size")
q["rel"] = q.w * q.n
q["ex"] = q.ret - q.spy
multi = q[q.n > 1].copy()
print(f"{len(q)} picks, {len(multi)} in months with 2+ picks; relative weight quantiles {multi.rel.quantile([0.1, 0.5, 0.9]).round(2).tolist()}")
multi["b"] = pd.qcut(multi.rel.rank(method="first"), 3, labels=["low", "mid", "high"])
g = multi.groupby("b", observed=True).ex
print(pd.DataFrame(dict(n=g.size(), mean_ex=g.mean(), median_ex=g.median(), t=g.mean() / (g.std() / np.sqrt(g.size())))).round(3).to_string())
multi["half"] = np.where(pd.to_datetime(multi.date).dt.year < 2021, "2016-20", "2021+")
print(multi.groupby(["half", "b"], observed=True).ex.mean().unstack().round(3).to_string())
c = multi.groupby("date").apply(lambda d: d.rel.rank().corr(d.ex.rank())).dropna()
print(f"within-month spearman(weight, excess): mean {c.mean():.3f}, t {c.mean() / (c.std() / np.sqrt(len(c))):.2f}, n months {len(c)}")
bk = q.groupby("date").apply(lambda d: pd.Series(dict(target=(d.w * d.ret).sum(), equal=d.ret.mean())))
for k in bk:
    print(f"{k}-weight book: mean month {bk[k].mean():.4f}, compounded {np.prod(1 + bk[k]) ** (12 / len(bk)) - 1:.3f}/yr")

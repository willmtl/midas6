"""Final QQQ wheel, earnings skip weighted by the reporting holdings: no new put while the summed weight of the names
reporting within the next 10 calendar days (report day or the day after, as earnings_block) is >= thr.
Weight = market cap within the name set (6 mega caps, or 21 large Nasdaq-100 names) on that session.
shortcut: market cap = today's Polygon weighted shares x split-adjusted close (no point-in-time share counts, buybacks
ignored) and weights are within the set, not the index (the 21 names ~ 65-75% of the Nasdaq-100); upgrade with Invesco
holdings history if a threshold ever matters. PLTR counts from its 2024-12-23 inclusion only.
  deck-stack exec backend -- python -m engine.experiments.wheel_earn_weight"""
import dataclasses
import json
import os

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

MEGA = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
BIG = MEGA + ("TSLA", "AVGO", "COST", "NFLX", "AMD", "PEP", "ADBE", "CSCO", "TMUS", "INTC", "QCOM", "TXN", "AMGN", "INTU", "ISRG", "PLTR")
JOIN = {"PLTR": "2024-12-23"}


def shares_now(names):
    fp = data.ROOT / "shares_now.json"
    out = json.loads(fp.read_text()) if fp.exists() else {}
    for tk in names:
        if tk not in out:
            r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?apiKey={os.environ['POLYGON_API_KEY']}"))["results"]
            out[tk] = r.get("weighted_shares_outstanding") or r["share_class_shares_outstanding"]
    fp.write_text(json.dumps(out))
    return out


def weight_block(sessions, names, days=10):
    """Per session: summed in-set market-cap weight of the names with a report in (s, s + days]."""
    s = pd.DatetimeIndex(sessions)
    sh = shares_now(names)
    mc = pd.DataFrame({k: data.bars(k, start="2019-01-01")["adj_close"] * sh[k] for k in names}).reindex(s).ffill()
    for k, d in JOIN.items():
        if k in mc:
            mc.loc[mc.index < d, k] = np.nan
    w = mc.div(mc.sum(axis=1), axis=0).fillna(0)
    hit = pd.DataFrame(False, s, names)
    for k in names:
        ev = pd.to_datetime(data.earnings(k).report_date).dropna()
        ev = np.sort(pd.concat([ev, ev + pd.Timedelta(days=1)]).values)
        hit[k] = np.searchsorted(ev, (s + pd.Timedelta(days=days)).values, "right") > np.searchsorted(ev, s.values, "right")
    return (w * hit).sum(axis=1), w


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    sess = pd.DatetimeIndex(bt.sessions)
    call = WH.rules(bt, "QQQ")["down+intra"]
    run = lambda puts: WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=puts, fill=0.5)
    fmt = lambda s: " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items())
    blk = WH.earnings_block(sess)
    print(f"{'base: 6 names, any':34s} blocked {blk.mean()*100:4.1f}%", fmt(WH.stats(run(~blk)[0])))
    print(f"{'no skip':34s} blocked  0.0%", fmt(WH.stats(run(None)[0])))
    for set_name, names in (("6", MEGA), ("21", BIG)):
        ws, w = weight_block(sess, names)
        print(f"set {set_name}: mean in-set weight of the 6 mega caps {w[[k for k in MEGA if k in w]].sum(axis=1).mean():.2f}; "
              f"window weight when >0: median {ws[ws > 0].median():.2f}")
        for thr in (1e-9, 0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
            b = ws >= thr
            print(f"{f'set {set_name}, weight >= {thr:.2f}':34s} blocked {b.mean()*100:4.1f}%", fmt(WH.stats(run(~b)[0])), flush=True)


if __name__ == "__main__":
    main()

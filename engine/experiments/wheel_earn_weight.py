"""Final QQQ wheel, earnings skip weighted by the reporting holdings: no new put while the summed weight of the names
reporting within the next 10 calendar days (report day or the day after, as earnings_block) is >= thr.
Name set: 6 mega caps, or 21 large Nasdaq-100 names. Two weightings:
  nport: actual QQQ weights from Invesco QQQ Trust N-PORT filings on SEC EDGAR (CIK 1067839, quarterly holdings,
      pctVal of the whole fund), carried forward between filings by the name's price relative to QQQ.
  mcap: point-in-time market cap = Polygon weighted shares as of each month start (v3 reference ?date=, under the
      symbol of the day: FB before 2022-06-09) rescaled to today's split basis x split-adjusted close, weight within
      the set (the 21 names ~ 65-75% of the Nasdaq-100).
Index membership: of the 21 only PLTR joined in 2020-2026 (2024-12-23, between two N-PORT dates). With pit=True (this
study) it weighs 0 until its first filing is public (forward-fill by availability only); pit=False (diary, descriptive)
back-fills the next filing's weight scaled back by price from the join day (look-ahead: that filing was not yet public).
The script prints each name's N-PORT coverage to check.
Walk-forward: each year from 2021, the (set, threshold) with the best Sharpe on all earlier days (base and no skip
included), applied that year; the OOS years chained vs the base wheel over the same days.
shortcut: chaining yearly returns of separate full runs ignores the position carried over a switch at the year end.
  deck-stack exec backend -- python -m engine.experiments.wheel_earn_weight"""
import dataclasses
import json
import os
import re
import urllib.error
import urllib.request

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
ISSUER = {"AAPL": r"Apple,? Inc", "MSFT": r"Microsoft", "NVDA": r"NVIDIA", "AMZN": r"Amazon\.com", "META": r"Facebook|Meta Platforms",
          "GOOGL": r"Alphabet", "TSLA": r"Tesla", "AVGO": r"Broadcom", "COST": r"Costco", "NFLX": r"Netflix", "AMD": r"Advanced Micro",
          "PEP": r"PepsiCo", "ADBE": r"Adobe", "CSCO": r"Cisco", "TMUS": r"T-Mobile", "INTC": r"Intel Corp", "QCOM": r"QUALCOMM",
          "TXN": r"Texas Instruments", "AMGN": r"Amgen", "INTU": r"Intuit,? Inc", "ISRG": r"Intuitive Surgical", "PLTR": r"Palantir"}
SEC_UA = {"User-Agent": "rotation-research admin@example.com"}
THRS = (1e-9, 0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40)


def qqq_nport():
    """Fund weight (fraction) of each of the 21 names on each N-PORT report date; GOOGL = both Alphabet classes."""
    def build():
        get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=SEC_UA), timeout=60).read().decode()
        f = json.loads(get("https://data.sec.gov/submissions/CIK0001067839.json"))["filings"]["recent"]
        rows = {}
        for form, acc in zip(f["form"], f["accessionNumber"]):
            if form != "NPORT-P":
                continue
            x = get(f"https://www.sec.gov/Archives/edgar/data/1067839/{acc.replace('-', '')}/primary_doc.xml")
            w = dict.fromkeys(ISSUER, 0.0)
            for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", x, re.S):
                name = re.search(r"<name>(.*?)</name>", b, re.S).group(1)
                for k, pat in ISSUER.items():
                    if re.match(pat, name, re.I):
                        w[k] += float(re.search(r"<pctVal>(.*?)</pctVal>", b).group(1)) / 100
            rows[pd.Timestamp(re.search(r"<repPdDate>(.*?)</repPdDate>", x).group(1))] = w
        return pd.DataFrame(rows).T.sort_index().replace(0.0, np.nan)
    return data._cached("qqq_nport", build)


def shares_pit(tk, months):
    """Polygon weighted shares as of each month start under the symbol of the day, on today's split basis."""
    def build():
        out = {}
        for m in months:
            sym = data._segments(tk, m.date(), m.date())[0][0]
            try:
                r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{sym}?date={m:%Y-%m-%d}"
                                         f"&apiKey={os.environ['POLYGON_API_KEY']}"))["results"]
            except urllib.error.HTTPError:
                r = {}
            out[m] = r.get("weighted_shares_outstanding") or r.get("share_class_shares_outstanding")
        return pd.DataFrame({"shares": pd.Series(out, dtype=float)})
    sh = data._cached(f"shares_pit/{tk}", build)["shares"].dropna()
    sp, last = data.splits(tk).sort_values("execution_date", ascending=False), sh.iloc[-1]
    for d in sh.index:   # counts before a later split are pre-split: keep the cumulative split factor nearest today's count
        f, cands = 1.0, [1.0]
        for _, s in sp[pd.to_datetime(sp.execution_date) > d].iterrows():
            f *= s.split_to / s.split_from; cands.append(f)
        sh[d] *= min(cands, key=lambda c: abs(np.log(sh[d] * c / last)))
    return sh


def weights(sessions, names, how, pit=False):
    """pit=True: point-in-time, each filing used only from ~60 days after its period end (no back-fill of a name that
    joined between filings). pit=False keeps the hindsight back-fill for descriptive use (engine.diary)."""
    s = pd.DatetimeIndex(sessions)
    full = pd.DataFrame({k: data.bars(k, start="2019-01-01")["adj_close"] for k in names}).ffill()
    px = full.reindex(s).ffill()
    if how == "mcap":
        months = pd.date_range("2019-12-01", s[-1], freq="MS")
        mc = px * pd.DataFrame({k: shares_pit(k, months) for k in names}).reindex(s, method="ffill")
        for k, d in JOIN.items():
            if k in mc:
                mc.loc[mc.index < d, k] = np.nan
        return mc.div(mc.sum(axis=1), axis=0).fillna(0)
    W = qqq_nport()[list(names)]
    rel = full.div(data.bars("QQQ", start="2019-01-01")["adj_close"], axis=0).ffill()
    base = W / rel.reindex(W.index, method="ffill")
    rel = rel.reindex(s).ffill()
    w = base.set_axis(base.index + pd.Timedelta(days=60)).reindex(s, method="ffill") * rel   # N-PORT is public ~60 days after the period end
    for k, d in JOIN.items():   # joined between filings: the next filing's weight, scaled back by price (hindsight; not pit)
        if k in w and not pit:
            m = (s >= d) & w[k].isna().values
            w.loc[m, k] = (base[k].reindex(s, method="bfill") * rel[k])[m]
    return w.fillna(0)


def weight_block(sessions, w, days=10):
    """Per session: summed weight of the names with a report in (s, s + days]."""
    s = pd.DatetimeIndex(sessions)
    hit = pd.DataFrame(False, s, w.columns)
    for k in w.columns:
        ev = pd.to_datetime(data.earnings(k).report_date).dropna()
        ev = np.sort(pd.concat([ev, ev + pd.Timedelta(days=1)]).values)
        hit[k] = np.searchsorted(ev, (s + pd.Timedelta(days=days)).values, "right") > np.searchsorted(ev, s.values, "right")
    return (w * hit).sum(axis=1)


def walk(curves):
    """Each year from 2021: the candidate with the best Sharpe on all earlier days, its returns that year, chained."""
    r = pd.DataFrame({k: e.pct_change() for k, e in curves.items()}).iloc[1:]
    out, picks = [], []
    for y in range(2021, r.index[-1].year + 1):
        past = r[r.index.year < y]
        best = (past.mean() / past.std()).idxmax()
        out.append(r.loc[r.index.year == y, best]); picks.append(f"{y}: {best}")
    return pd.concat(out), picks


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    sess = pd.DatetimeIndex(bt.sessions)
    call = WH.rules(bt, "QQQ")["down+intra"]
    run = lambda puts: WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=puts, fill=0.5)[0]
    fmt = lambda s: " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items())
    W = qqq_nport()
    print(f"N-PORT: {len(W)} filings {W.index[0].date()}..{W.index[-1].date()}; filings holding each name:",
          {k: int(v) for k, v in W.notna().sum().items()}, "PLTR first:", W.PLTR.first_valid_index().date())
    blk = WH.earnings_block(sess)
    common = {"base: 6 names, any": run(~blk), "no skip": run(None)}
    for k, e in common.items():
        print(f"{k:34s} blocked {(blk.mean() if k[0] == 'b' else 0)*100:4.1f}%", fmt(WH.stats(e)))
    for how in ("nport", "mcap"):
        curves = dict(common)
        for set_name, names in (("6", MEGA), ("21", BIG)):
            w = weights(sess, names, how, pit=True)
            ws = weight_block(sess, w)
            print(f"{how} set {set_name}: mean weight of the 6 mega caps {w[[k for k in MEGA if k in w]].sum(axis=1).mean():.2f}, "
                  f"of the set {w.sum(axis=1).mean():.2f}; window weight when >0: median {ws[ws > 0].median():.2f}")
            for thr in THRS:
                b = ws >= thr
                curves[k := f"{how} set {set_name} >= {thr:.2f}"] = run(~b)
                print(f"{k:34s} blocked {b.mean()*100:4.1f}%", fmt(WH.stats(curves[k])), flush=True)
        oos, picks = walk(curves)
        b0 = common["base: 6 names, any"]
        b0 = b0[b0.index[b0.index < oos.index[0]][-1]:]
        e = (1 + oos).cumprod().reindex(b0.index).fillna(1.0)
        d = oos - b0.pct_change().reindex(oos.index)
        print(f"walk-forward {how}:", "; ".join(picks))
        print(f"  OOS chained 2021+ {fmt(WH.stats(e))}\n  base same days   {fmt(WH.stats(b0))}\n"
              f"  diff {d.mean()*252*100:+.2f}%/yr t {d.mean()/d.std()*len(d)**.5:+.2f}", flush=True)


if __name__ == "__main__":
    main()

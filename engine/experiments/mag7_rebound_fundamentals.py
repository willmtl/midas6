"""Mag 7 rebound vs fundamentals: in a QQQ rebound, does the Mag 7 name with the best fundamentals rebound fastest?
Episodes: QQQ closes >= 10% below its running high; the episode ends at a new high. Two entries per episode: the
trough close (hindsight) and the first close 10% above the running low (once 10%+ down) while still in the episode (tradable).
Fundamentals point-in-time at the entry (SEC EDGAR companyfacts, only quarters filed on or before the entry): TTM
revenue growth YoY, TTM operating margin, TTM FCF margin, TTM net income growth; composite = mean rank of the four.
Outcome: each name's return over 20/60/120 sessions after entry minus the Mag 7 equal-weight mean, and sessions to
regain its own pre-trough high. Control: the name's own fall (deeper falls bounce harder, beta).
Baseline: the same composite at every month-end (no rebound condition) vs the next 60 sessions.
  deck-stack exec backend -- python -m engine.experiments.mag7_rebound_fundamentals"""
import os
import numpy as np
import pandas as pd
from engine import data
from fetch_financial_history import _cik_map, _get, _extract_reports

MAG7 = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
FACTORS = ("rev_g", "op_m", "fcf_m", "ni_g")
HS = (20, 60, 120)


def fundamentals():
    cik = _cik_map()
    out = {}
    for tk in MAG7:
        cf = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[tk]:010d}.json")
        r = pd.DataFrame(_extract_reports(cf)).dropna(subset=["avail_date"]).sort_values("period_end")
        out[tk] = r.assign(period_end=pd.to_datetime(r.period_end), avail_date=pd.to_datetime(r.avail_date))
    return out


def snapshot(fund, day):
    """Factor values per name from quarters filed on or before `day` (needs 8 quarters for the YoY)."""
    rows = {}
    for tk, r in fund.items():
        q = r[r.avail_date < day].tail(8)   # filed that day may be after the close
        if len(q) < 8:
            continue
        a, b = q.iloc[4:], q.iloc[:4]
        rev, rev0 = a.revenue.sum(), b.revenue.sum()
        ni, ni0 = a.net_income.sum(), b.net_income.sum()
        rows[tk] = dict(rev_g=rev / rev0 - 1, op_m=a.operating_income.sum() / rev,
                        fcf_m=a.free_cash_flow.sum() / rev, ni_g=(ni - ni0) / abs(ni0) if ni0 else np.nan)
    f = pd.DataFrame(rows).T.astype(float)
    return f.assign(score=f[list(FACTORS)].rank().mean(axis=1))


def episodes(qqq, dd=0.10, bounce=0.10):
    """[(peak, trough, tradable entry or None, end)] of QQQ drawdowns >= dd."""
    hi = qqq.cummax(); under = qqq / hi - 1 < 0; out = []
    grp = (~under).cumsum()
    for _, s in qqq[under].groupby(grp[under]):
        if (s / hi[s.index] - 1).min() > -dd:
            continue
        tr = s.idxmin(); low = s.cummin()                            # running low: the final trough is hindsight
        hit = s[(s >= low * (1 + bounce)) & (low / hi[s.index] - 1 <= -dd)]
        out.append((qqq[:s.index[0]].index[-2], tr, hit.index[0] if len(hit) else None, s.index[-1]))
    return out


def outcomes(px, day, peak):
    i = px.index.get_loc(day)
    r = {f"r{h}": px.iloc[min(i + h, len(px) - 1)] / px.iloc[i] - 1 for h in HS}
    ex = pd.DataFrame(r).sub(pd.DataFrame(r).mean(), axis=1).add_prefix("x")
    prior_hi = px[peak:day].max()
    rec = {tk: next((k for k, v in enumerate(px[tk].iloc[i:]) if v >= prior_hi[tk]), np.nan) for tk in px}
    fall = px.loc[day] / prior_hi - 1
    return pd.DataFrame(r).join(ex).assign(rec=pd.Series(rec), fall=fall)


def spearman(a, b):
    m = a.notna() & b.notna()
    return a[m].rank().corr(b[m].rank()) if m.sum() >= 4 else np.nan


def main():
    px = pd.DataFrame({tk: data.bars(tk, "2012-06-01").adj_close for tk in MAG7}).ffill()
    qqq = data.bars("QQQ", "2012-06-01").adj_close
    fund = fundamentals()
    rows = []
    for peak, tr, trade, end in episodes(qqq):
        for kind, day in (("trough", tr), ("tradable", trade)):
            if day is None or day < pd.Timestamp("2013-06-01"):
                continue
            f = snapshot(fund, day); o = outcomes(px[f.index], day, peak)
            rows.append(dict(kind=kind, day=day.date(), qqq_dd=qqq[day] / qqq[:day].max() - 1, n=len(f),
                             best=f.score.idxmax(), worst=f.score.idxmin(),
                             fastest60=o.r60.idxmax(),
                             **{f"rho_{h}": spearman(f.score, o[f"r{h}"]) for h in HS},
                             **{f"rho_{k}_60": spearman(f[k], o.r60) for k in FACTORS},
                             rho_fall_60=spearman(-o.fall, o.r60),
                             rho_rec=spearman(f.score, -o.rec), rho_fall_rec=spearman(o.fall, -o.rec),
                             best_x60=o.loc[f.score.idxmax(), "xr60"], worst_x60=o.loc[f.score.idxmin(), "xr60"],
                             top3_x60=o.loc[f.score.nlargest(3).index, "xr60"].mean(),
                             bot3_x60=o.loc[f.score.nsmallest(3).index, "xr60"].mean(),
                             rho_score_fall=spearman(f.score, -o.fall)))
    ep = pd.DataFrame(rows)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    show = ["kind", "day", "qqq_dd", "n", "best", "worst", "fastest60", "rho_20", "rho_60", "rho_120", "rho_rec",
            "rho_fall_60", "rho_score_fall", "best_x60", "worst_x60", "top3_x60", "bot3_x60"]
    print(ep[show].round(2).to_string(index=False))
    for kind, g in ep.groupby("kind"):
        num = g.select_dtypes("number").drop(columns=["n"])
        t = num.mean() / (num.std() / len(g) ** .5)
        print(f"\n{kind}: n={len(g)} episodes, mean (t)")
        print(pd.DataFrame({"mean": num.mean(), "t": t}).round(3).to_string())
    # baseline: every month-end, no rebound condition
    base = []
    for day in px.resample("ME").last().index:
        day = px.index[px.index <= day][-1]
        if day < pd.Timestamp("2013-06-01") or px.index.get_loc(day) + 60 >= len(px):
            continue
        f = snapshot(fund, day); i = px.index.get_loc(day)
        r60 = px[f.index].iloc[i + 60] / px[f.index].iloc[i] - 1
        base.append(dict(rho=spearman(f.score, r60), spread=r60[f.score.nlargest(3).index].mean() - r60[f.score.nsmallest(3).index].mean()))
    b = pd.DataFrame(base)
    print(f"\nbaseline month-ends n={len(b)}: rho_60 mean {b.rho.mean():.3f}, top3-bot3 60d {b.spread.mean():.3%} "
          f"(overlapping windows, t not valid; sign check only)")
    _dst = data.ROOT / "mag7_rebound_fundamentals.csv"
    _tmp = str(_dst) + ".tmp"
    ep.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)


if __name__ == "__main__":
    main()

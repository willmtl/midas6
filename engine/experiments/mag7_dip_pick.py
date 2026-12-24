"""Which Mag 7 name to buy in a QQQ dip (follow-up to mag7_rebound_fundamentals: the deepest own fall bounced most).
Episodes: QQQ closes >= dd below its running high (10% and 7%); the episode ends at a new QQQ high. Entries: "dip" =
the first close at -dd (tradable, still falling), "bounce" = first close 10% above the running low after the dip (tradable), "trough"
(hindsight). Pick rules, all read at the entry close: fall = deepest drop from its own high since the QQQ peak,
beta = 252d beta to QQQ, asym = 252d up-day minus down-day beta, vol = 60d realized vol, rs = best 60d return before entry (strongest), fund_best /
fund_worst = EDGAR composite (Mag 7 only). Benchmarks: ew = equal-weight basket, QQQ. Holds: 20/60/120 sessions and
"end" = until QQQ regains its high (open episodes: to the last bar). Paired vs ew: mean excess, t, hit rate.
OOS: same price rules on 19 non-Mag 7 large caps (mag7_rotation.OTHERS), rules picked on Mag 7.
  deck-stack exec backend -- python -m engine.experiments.mag7_dip_pick"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.mag7_rebound_fundamentals import MAG7, fundamentals, snapshot
from engine.experiments.mag7_rotation import OTHERS

HOLDS = (20, 60, 120, "end")
START = pd.Timestamp("2013-06-01")


def episodes(qqq, dd):
    """[(peak, dip, trough, bounce or None, end)] of QQQ drawdowns >= dd."""
    hi = qqq.cummax(); dds = qqq / hi - 1; under = dds < 0; grp = (~under).cumsum(); out = []
    for _, s in qqq[under].groupby(grp[under]):
        d = dds[s.index]
        if d.min() > -dd:
            continue
        tr = s.idxmin(); hit = s[(s >= s.cummin() * 1.10) & (s.index >= d[d <= -dd].index[0])]   # running low: the final trough is hindsight
        out.append((qqq[:s.index[0]].index[-2], d[d <= -dd].index[0], tr, hit.index[0] if len(hit) else None, s.index[-1]))
    return out


def picks(px, ret, qr, day, peak, fund):
    i = px.index.get_loc(day); live = px.columns[px.iloc[max(i - 252, 0)].notna() & px.loc[day].notna()]
    w = ret[live].iloc[i - 251:i + 1]; q = qr.iloc[i - 251:i + 1]
    out = {"fall": (px.loc[day, live] / px.loc[peak:day, live].max() - 1).idxmin(),
           "beta": w.apply(lambda c: c.cov(q) / q.var()).idxmax(),
           "vol": w.iloc[-60:].std().idxmax(),
           "rs": (px.loc[day, live] / px[live].iloc[i - 60] - 1).idxmax(),
           "asym": (w[q > 0].apply(lambda c: c.cov(q[q > 0]) / q[q > 0].var())
                    - w[q < 0].apply(lambda c: c.cov(q[q < 0]) / q[q < 0].var())).idxmax()}
    if fund is not None:
        f = snapshot(fund, day)
        out |= {"fund_best": f.score.idxmax(), "fund_worst": f.score.idxmin()}
    return out, live


def run(names, fund, qqq, label):
    px = pd.DataFrame({tk: data.bars(tk, "2012-06-01").adj_close for tk in names}).reindex(qqq.index).ffill()
    ret = px.pct_change(); qr = qqq.pct_change()
    for dd in (0.10, 0.07):
        rows = []
        for peak, dip, tr, bo, end in episodes(qqq, dd):
            for kind, day in (("dip", dip), ("bounce", bo), ("trough", tr)):
                if day is None or day < START:
                    continue
                pk, live = picks(px, ret, qr, day, peak, fund); i = px.index.get_loc(day)
                for h in HOLDS:
                    j = min(px.index.get_loc(end) + 1, len(px) - 1) if h == "end" else min(i + h, len(px) - 1)
                    r = px[live].iloc[j] / px[live].iloc[i] - 1
                    rows.append(dict(dd=dd, kind=kind, day=day.date(), hold=h, ew=r.mean(), qqq=qqq.iloc[j] / qqq.iloc[i] - 1,
                                     **{k: r[v] for k, v in pk.items()}, **{f"{k}_tk": v for k, v in pk.items()}))
        ep = pd.DataFrame(rows)
        rules = [c for c in ("fall", "beta", "vol", "rs", "asym", "fund_best", "fund_worst") if c in ep]
        print(f"\n=== {label} QQQ dd >= {dd:.0%}: {ep.day.nunique()} entries ===")
        for (kind, h), g in ep.groupby(["kind", "hold"], sort=False):
            x = g[rules].sub(g.ew, axis=0)
            line = "  ".join(f"{k} {g[k].mean():+.1%}/{x[k].mean():+.1%} t{x[k].mean() / x[k].std() * len(g) ** .5:+.1f} hit{(x[k] > 0).mean():.0%}"
                             for k in rules)
            print(f"{kind:6} {str(h):>3} n={len(g):2}  ew {g.ew.mean():+.1%} qqq {g.qqq.mean():+.1%} | {line}")
        if dd == 0.10:
            show = ep[(ep.hold == 60) & (ep.kind != "trough")]
            print(show[["kind", "day", "ew", "qqq", *rules, *[f"{k}_tk" for k in rules]]].round(2).to_string(index=False))
        _dst = data.ROOT / f"mag7_dip_pick_{label}_{int(dd * 100)}.csv"
        _tmp = str(_dst) + ".tmp"
        ep.to_csv(_tmp, index=False)
        os.replace(_tmp, _dst)


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    qqq = data.bars("QQQ", "2012-06-01").adj_close
    print("cell = pick mean return / mean excess vs ew, t of excess, hit rate vs ew")
    run(MAG7, fundamentals(), qqq, "mag7")
    run(OTHERS, None, qqq, "others")


if __name__ == "__main__":
    main()

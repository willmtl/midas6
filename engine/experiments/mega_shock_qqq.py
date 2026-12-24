"""Standalone event study: a large Nasdaq-100 holding (the 21 of wheel_earn_weight) moves >= MOVE in one session.
Does QQQ act differently after it? QQQ next 1/5/7 sessions vs control days with the same QQQ day move (+-0.5%)
and no shock, split by up/down shock, earnings (report day or the day after) vs no news, and by the shock's
N-PORT contribution to QQQ (weight * move). Also 7-session drop risk (put side) and rise (call side).
  deck-stack exec backend -- python -m engine.experiments.mega_shock_qqq"""
import numpy as np
import pandas as pd

from engine import data
from engine.experiments.wheel_earn_weight import BIG, weights

MOVE = 0.08


def fwd(c, n):
    return c.shift(-n) / c - 1


def returns(q=None, px=None):
    """QQQ close, split-fixed daily returns of the 21 names (or px's raw closes) with bad prints masked, and earnings-day flags."""
    q = data.bars("QQQ")["close"] if q is None else q
    sess = q.index
    px = (pd.DataFrame({k: data.bars(k)["close"] for k in BIG}) if px is None else px).reindex(sess)
    r = px.pct_change()
    for k in px.columns:   # bars are unadjusted: undo the split on its execution day
        for _, sp in data.splits(k).iterrows():
            d = pd.Timestamp(sp.execution_date)
            if d in r.index:
                r.loc[d, k] = (1 + r.loc[d, k]) * sp.split_to / sp.split_from - 1
    bad = (r.abs() >= MOVE) & (r.shift(-1).abs() >= MOVE) & (r * r.shift(-1) < 0)   # bad print: e.g. NVDA 2026-11-20
    r = r.mask(bad | bad.shift(1, fill_value=False))
    earn = pd.DataFrame(False, index=sess, columns=px.columns)
    for k in px.columns:
        d = pd.to_datetime(data.earnings(k).report_date)
        i = sess.searchsorted(d)
        for j in i:
            earn.iloc[[x for x in (j, j + 1) if x < len(sess)], earn.columns.get_loc(k)] = True
    return q, r, earn


def main():
    q, r, earn = returns()
    sess = q.index
    w = weights(sess, BIG, "nport", pit=True).reindex(sess).ffill()
    qr = q.pct_change()
    F = pd.DataFrame({"d0": qr, "f1": fwd(q, 1), "f5": fwd(q, 5), "f7": fwd(q, 7),
                      "min7": q[::-1].rolling(7, min_periods=7).min()[::-1].shift(-1) / q - 1,
                      "rv5": qr[::-1].rolling(5).std()[::-1].shift(-1) * np.sqrt(252)})
    F["dip"] = (F.min7 < -0.03).astype(float).where(F.min7.notna())
    rows = []
    for d in sess[1:]:
        hit = r.loc[d][r.loc[d].abs() >= MOVE].dropna()
        if hit.empty:
            continue
        k = hit.abs().idxmax()
        rows.append(dict(date=d, tk=k, move=hit[k], contrib=hit[k] * (w.loc[d, k] if k in w else np.nan),
                         earn=bool(earn.loc[d, k])))
    ev = pd.DataFrame(rows).set_index("date").join(F).dropna(subset=["f7"])
    ctrl_pool = F.drop(ev.index, errors="ignore").dropna(subset=["f7"])
    print(f"QQQ {sess[0].date()}..{sess[-1].date()}  events {len(ev)}  (earnings {ev.earn.sum()})")

    def ctrl(sub):   # control: non-event days whose QQQ day move is within 0.5% of each event's, averaged per event
        out = []
        for d0 in sub.d0:
            m = ctrl_pool[(ctrl_pool.d0 - d0).abs() <= 0.005]
            out.append(m[["f1", "f5", "f7", "min7", "rv5", "dip"]].mean())
        return pd.DataFrame(out).mean()

    def show(name, sub):
        if len(sub) < 5:
            print(f"{name:34s} n {len(sub):3d}  too few")
            return
        c = ctrl(sub)
        ex = sub.f5 - [ctrl_pool[(ctrl_pool.d0 - x).abs() <= 0.005].f5.mean() for x in sub.d0]
        pos, keep, last = sess.get_indexer(sub.index), [], -5   # events cluster: t on events >= 5 sessions apart (f5 windows overlap)
        for i, p_ in enumerate(pos):
            if p_ - last >= 5:
                keep.append(i); last = p_
        ex = ex.iloc[keep] if hasattr(ex, "iloc") else np.asarray(ex)[keep]
        t = ex.mean() / ex.std() * np.sqrt(len(ex))
        print(f"{name:34s} n {len(sub):3d}  QQQd0 {sub.d0.mean()*100:+5.2f}  f1 {sub.f1.mean()*100:+5.2f} ({c.f1*100:+5.2f})  "
              f"f5 {sub.f5.mean()*100:+5.2f} ({c.f5*100:+5.2f}) t {t:+4.1f}  f7 {sub.f7.mean()*100:+5.2f} ({c.f7*100:+5.2f})  "
              f"7d dip<-3% {(sub.min7 < -0.03).mean()*100:3.0f}% ({c.dip*100:3.0f}%)  "
              f"rv5 {sub.rv5.mean()*100:4.1f} ({c.rv5*100:4.1f})")

    print("columns: event mean (control same-QQQ-move mean); t = f5 excess vs control")
    for name, sub in [("all", ev), ("up", ev[ev.move > 0]), ("down", ev[ev.move < 0]),
                      ("up earnings", ev[(ev.move > 0) & ev.earn]), ("up no earnings", ev[(ev.move > 0) & ~ev.earn]),
                      ("down earnings", ev[(ev.move < 0) & ev.earn]), ("down no earnings", ev[(ev.move < 0) & ~ev.earn]),
                      ("up contrib>=0.5%", ev[ev.contrib >= 0.005]), ("down contrib<=-0.5%", ev[ev.contrib <= -0.005]),
                      ("NVDA up", ev[(ev.tk == "NVDA") & (ev.move > 0)]), ("NVDA down", ev[(ev.tk == "NVDA") & (ev.move < 0)]),
                      ("up, QQQ day <+0.5%", ev[(ev.move > 0) & (ev.d0 < 0.005)]),
                      ("down, QQQ day >-0.5%", ev[(ev.move < 0) & (ev.d0 > -0.005)]),
                      ("all 2019-22", ev[ev.index.year <= 2022]), ("all 2023+", ev[ev.index.year >= 2023])]:
        show(name, sub)
    print(ev.sort_values("contrib").iloc[np.r_[0:5, -5:0]][["tk", "move", "contrib", "earn", "d0", "f5"]].round(4))


if __name__ == "__main__":
    main()

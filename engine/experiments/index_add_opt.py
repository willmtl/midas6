"""S&P 500 adds and drops in option prices (new idea 3): does the extra implied move of the expiration that spans the
effective date cover the rebalance move and the spread? Events from index_add.changes() (Wikipedia effective dates), 2020-03+.
eff = effective date; index funds trade the close of eff-1. Entry a = eff-4 sessions (the announcement is usually ~5
sessions before eff), 15:50 NBBO (ThetaData 5m chains). Event straddle: ATM strike (spot from put-call parity), first
expiration >= eff-1, bought at the ask at a and sold at the bid at 15:50 on eff (short: the reverse). Control: the same
ticker 21 sessions earlier, same hold length and DTE rule (no event). Front term structure where an expiration falls
between a and eff-1: extra implied event move = sqrt(max(0, s2^2 T2 - s1^2 T2)) (flat base vol at s1).
  deck-stack exec backend -- timeout 3h env THREADS=1 python -m engine.experiments.index_add_opt"""
import sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol
from engine.experiments.index_add import changes
from engine.experiments.swing_wheel.swing_cc_fetch import expirations

CAL = D.bars("QQQ").index
NY, OUT = "America/New_York", "engine/reports/index_add_opt"


def chain(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    q = q[(q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta("15h50min")) & (q.bid > 0) & (q.ask > 0)]
    return q if len(q) else None


def straddle(q, d, e, k=None):
    c, p = q[q.right == "C"].set_index("strike"), q[q.right == "P"].set_index("strike")
    ks = c.index.intersection(p.index)
    if not len(ks): return None
    cm, pm = (c.bid + c.ask)[ks] / 2, (p.bid + p.ask)[ks] / 2
    if k is None: k = (cm - pm).abs().idxmin()
    if k not in ks: return None
    s, T = k + cm[k] - pm[k], max((e - d).days, 1) / 365
    iv = np.nanmean([implied_vol(cm[k], s, k, T, "C"), implied_vol(pm[k], s, k, T, "P")])
    return dict(k=k, s=s, T=T, ask=c.ask[k] + p.ask[k], bid=c.bid[k] + p.bid[k], mid=cm[k] + pm[k], iv=iv)


def leg(t, a, x, ex):
    """straddle bought at a, closed at x on the first expiration >= x - 1 session; also the front expiration in (a, x-1)."""
    i = CAL.get_loc(x); e2 = ex[ex >= CAL[i - 1]]
    if not len(e2) or (e2[0] - a).days > 60: return None
    e2 = e2[0]; q0, q1 = chain(t, a, e2), chain(t, x, e2)
    if q0 is None or q1 is None: return None
    s0 = straddle(q0, a, e2)
    if s0 is None: return None
    s1 = straddle(q1, x, e2, s0["k"])
    if s1 is None: return None
    r = dict(e2=e2, iv2=s0["iv"], spr=(s0["ask"] - s0["bid"]) / s0["mid"], imp=s0["mid"] / s0["s"], move=s1["s"] / s0["s"] - 1,
             long=s1["bid"] / s0["ask"] - 1, short=1 - s1["ask"] / s0["bid"], mid=s1["mid"] / s0["mid"] - 1)
    e1 = ex[(ex > a) & (ex < CAL[i - 1])]
    if len(e1):
        q = chain(t, a, e1[-1]); f = straddle(q, a, e1[-1]) if q is not None else None
        if f is not None and np.isfinite(f["iv"] * s0["iv"]):
            r.update(iv1=f["iv"], ev=np.sqrt(max(0, s0["iv"] ** 2 - f["iv"] ** 2) * s0["T"]))
    return r


t = changes(); t["date"] = pd.to_datetime(t.date, errors="coerce")
ev = pd.concat([t.dropna(subset=[g])[["date", g]].rename(columns={g: "t"}).assign(grp=g) for g in ("added", "removed")])
ev = ev[(ev.date >= "2020-03-01") & (ev.date <= CAL[-2])]
rows = []
for _, x in ev.iterrows():
    try:
        eff = CAL[CAL.searchsorted(x.date)]; i = CAL.get_loc(eff)
        ex = pd.DatetimeIndex(pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values())
        if not len(ex): continue
        for kind, sh in (("event", 0), ("control", 21)):
            r = leg(x.t, CAL[i - 4 - sh], CAL[i - sh], ex)
            if r: rows.append(dict(t=x.t, grp=x.grp, eff=eff, kind=kind, **r))
    except Exception as err: print("skip", x.t, x.date, err, file=sys.stderr, flush=True)
X = pd.DataFrame(rows); X["oos"] = X.eff >= "2024-01-01"
X.to_csv(OUT + "_rows.csv", index=False)
liq = X.spr <= 0.20


def line(v, o):
    v = v.dropna() * 100
    if not len(v): return "n 0"
    top = v.nlargest(max(1, len(v) // 20))
    return (f"n {len(v):3d} median {v.median():+6.1f}% win {(v > 0).mean():4.0%} ex-top5% mean {v.drop(top.index).mean():+6.1f} "
            f"worst {v.min():+5.0f} best {v.max():+5.0f} | IS med {v[~o[v.index]].median():+6.1f} n{(~o[v.index]).sum()} "
            f"OOS med {v[o[v.index]].median():+6.1f} n{o[v.index].sum()}")


out = [f"events {len(ev)} (added {(ev.grp == 'added').sum()}, removed {(ev.grp == 'removed').sum()}); legs with quotes {len(X)}; "
       f"liquid (straddle spread <= 20% of mid) {liq.sum()}"]
for g in ("added", "removed"):
    for k in ("event", "control"):
        Y = X[liq & (X.grp == g) & (X.kind == k)]
        if not len(Y): continue
        out.append(f"\n== {g} {k}: IV {Y.iv2.median():.1%} implied straddle/spot {Y.imp.median():.2%} |move a->eff| median "
                   f"{Y.move.abs().median():.2%} (p90 {Y.move.abs().quantile(.9):.2%}), spread {Y.spr.median():.1%}")
        for c in ("long", "short", "mid"): out.append(f"  {c:5s} " + line(Y[c], Y.oos))
    E, C = (X[liq & (X.grp == g) & (X.kind == k)].set_index(["t", "eff"]) for k in ("event", "control"))
    m = E.join(C[["iv2", "long", "short"]], rsuffix="_c", how="inner")
    if len(m): out.append(f"  paired event - control (n {len(m)}): IV {(m.iv2 - m.iv2_c).median() * 100:+.1f} pts, "
                          f"long {(m.long - m.long_c).median() * 100:+.1f}%, short {(m.short - m.short_c).median() * 100:+.1f}% (medians)")
    F = X[liq & (X.grp == g) & (X.kind == "event")].dropna(subset=["ev"])
    if len(F): out.append(f"  front expiry before the rebalance (n {len(F)}): extra implied event move median {F.ev.median():.2%}, "
                          f"realized |move a->eff| {F.move.abs().median():.2%}; realized > implied in {(F.move.abs() > F.ev).mean():.0%}")
print("\n".join(out)); open(OUT + ".txt", "w").write("\n".join(out) + "\n")

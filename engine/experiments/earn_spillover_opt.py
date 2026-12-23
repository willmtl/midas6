"""Earnings uncertainty transfer in option prices (docs/things_to_try.md item 21). After a chipmaker leader reports, do the
ATM straddles of peers that have not reported yet reprice enough for their own later earnings move?
Leader reaction day dL (BeforeMarket: report date, AfterMarket: next session; unknown timing dropped). Peers report 2+
sessions after dL and within 35 days. Peer straddle = ATM strike (call mid ~ put mid; spot from put-call parity, so
splits do not matter), first expiration on or after the peer's reaction day dP. Quotes: ThetaData EOD NBBO (stock
options stop at 16:00). Trades at the ask, exits at the bid:
  rep   = buy at d0 (session before dL), sell at dL: the repricing itself
  hold  = buy at dL (after the leader), sell at dP (the peer's own reaction day)
  short = sell at dL at the bid, buy back at dP at the ask
Buckets: leader |reaction| and peer ATM IV change d0 -> dL, terciles fixed on IS 2020-23. OOS 2024+.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -m engine.experiments.earn_spillover_opt"""
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol

LEAD = ["NVDA", "AMD", "AVGO", "TSM", "MU", "INTC", "ASML", "QCOM"]
PEER = ["NVDA", "AMD", "AVGO", "MU", "INTC", "ASML", "QCOM", "AMAT", "LRCX", "KLAC", "MRVL", "TXN", "ARM", "SMCI"]
CAL = D.bars("QQQ").index
OUT = "engine/reports/earn_spillover_opt"


def react(t):
    e = D.earnings(t); e = e[e.when.isin(["BeforeMarket", "AfterMarket"])].copy()
    e["r"] = pd.to_datetime(e.report_date); e = e[(e.r >= "2020-01-01") & (e.r < CAL[-1])]
    e["d"] = [CAL[CAL.searchsorted(x, "left" if w == "BeforeMarket" else "right")] for x, w in zip(e.r, e.when)]
    return e[(e.d >= "2020-03-01")].dropna(subset=["d"]).d.drop_duplicates().sort_values().tolist()


_ch = {}
def chain(t, y):
    if (t, y) not in _ch:
        c = D.chain_eod(t, y); c = c[(c.bid > 0) & (c.ask > 0)]
        _ch[t, y] = {d: g for d, g in c.groupby("date")}
    return _ch[t, y]


def straddle(t, d, e, k=None):
    """(strike, spot, ask, bid, mid, atm iv) of the straddle on expiration e at day d; k None = ATM by call-put mid gap."""
    g = chain(t, d.year).get(d)
    if g is None: return None
    g = g[g.expiration == e]
    c, p = g[g.right == "C"].set_index("strike"), g[g.right == "P"].set_index("strike")
    ks = c.index.intersection(p.index)
    if not len(ks): return None
    cm, pm = (c.bid + c.ask)[ks] / 2, (p.bid + p.ask)[ks] / 2
    if k is None: k = (cm - pm).abs().idxmin()
    if k not in ks: return None
    s, T = k + cm[k] - pm[k], max((e - d).days, 1) / 365
    iv = np.nanmean([implied_vol(cm[k], s, k, T, "C"), implied_vol(pm[k], s, k, T, "P")])
    return dict(k=k, s=s, ask=c.ask[k] + p.ask[k], bid=c.bid[k] + p.bid[k], mid=cm[k] + pm[k], iv=iv)


rows = []
R = {t: react(t) for t in sorted(set(LEAD + PEER))}
cl = {t: D.bars(t).close for t in LEAD}
for L in LEAD:
    for dL in R[L]:
        i = CAL.get_loc(dL); d0 = CAL[i - 1]
        lm = cl[L].asof(dL) / cl[L].asof(d0) - 1
        for P in PEER:
            if P == L: continue
            nxt = [x for x in R[P] if x > dL]
            if not nxt or nxt[0] <= CAL[min(i + 1, len(CAL) - 1)] or (nxt[0] - dL).days > 35: continue
            dP = nxt[0]
            try:
                g0 = chain(P, d0.year).get(d0)
                if g0 is None: continue
                ex = sorted(g0.expiration[g0.expiration >= dP].unique())
                if not ex: continue
                e = ex[0]
                a0 = straddle(P, d0, e); a1 = straddle(P, dL, e)
                if a0 is None or a1 is None: continue
                b1 = straddle(P, dL, e, a0["k"]); x = straddle(P, dP, e, a1["k"])
                if b1 is None or x is None: continue
                rows.append(dict(L=L, P=P, dL=dL, dP=dP, lm=lm, piv0=a0["iv"], piv1=a1["iv"], imp1=a1["mid"] / a1["s"],
                                 pmove=x["s"] / a1["s"] - 1, spr=(a1["ask"] - a1["bid"]) / a1["mid"],
                                 rep=b1["bid"] / a0["ask"] - 1, hold=x["bid"] / a1["ask"] - 1, short=1 - x["ask"] / a1["bid"],
                                 hold_mid=x["mid"] / a1["mid"] - 1))
            except Exception as err: print("skip", L, P, dL.date(), err, file=sys.stderr, flush=True)
X = pd.DataFrame(rows); X["oos"] = X.dL >= "2024-01-01"; X["div"] = X.piv1 - X.piv0
X.to_csv(OUT + "_rows.csv", index=False)


def line(v, o):
    v = v.dropna() * 100
    if not len(v): return "n 0"
    top = v.nlargest(max(1, len(v) // 20))
    return (f"n {len(v):4d} median {v.median():+6.1f}% win {(v > 0).mean():4.0%} trim10 {v.clip(*v.quantile([.1, .9])).mean():+6.1f} "
            f"ex-top5% mean {v.drop(top.index).mean():+6.1f} worst {v.min():+6.0f} | IS med {(v[~o[v.index]]).median():+6.1f} "
            f"n{(~o[v.index]).sum()} OOS med {(v[o[v.index]]).median():+6.1f} n{o[v.index].sum()}")


out = [f"pairs {len(X)} (IS {(~X.oos).sum()}, OOS {X.oos.sum()}), leaders {X.L.nunique()}, peers {X.P.nunique()}",
       f"median peer ATM IV change d0->dL {X['div'].median() * 100:+.2f} vol pts; median straddle spread {X.spr.median():.1%} of mid"]
IS = X[~X.oos]
qa, qb = IS.lm.abs().quantile([1 / 3, 2 / 3]), IS["div"].quantile([1 / 3, 2 / 3])
X["lb"] = np.digitize(X.lm.abs(), qa); X["vb"] = np.digitize(X["div"], qb)
for c in ("rep", "hold", "hold_mid", "short"):
    out.append(f"\n== {c}  all: " + line(X[c], X.oos))
    for b in range(3): out.append(f"  leader |move| T{b + 1}: " + line(X[X.lb == b][c], X.oos))
    for b in range(3): out.append(f"  peer dIV T{b + 1}:     " + line(X[X.vb == b][c], X.oos))
    out.append("  big leader move, small dIV (T3, T1): " + line(X[(X.lb == 2) & (X.vb == 0)][c], X.oos))
    out.append("  small leader move, big dIV (T1, T3): " + line(X[(X.lb == 0) & (X.vb == 2)][c], X.oos))
# does dL's implied move predict the peer's own move? realized |move| / implied (straddle mid / spot ~ 0.8 x expected |move|)
X["ratio"] = X.pmove.abs() / (X.imp1 / 0.8)
out.append(f"\nrealized |peer move dL->dP| / implied move at dL (x0.8 straddle rule): median {X.ratio.median():.2f}, "
           f"IS {X[~X.oos].ratio.median():.2f}, OOS {X[X.oos].ratio.median():.2f}")
for b in range(3): out.append(f"  peer dIV T{b + 1}: median ratio {X[X.vb == b].ratio.median():.2f} n {(X.vb == b).sum()}")
out.append(f"corr(dIV, |peer move| - implied): {X['div'].corr(X.pmove.abs() - X.imp1 / 0.8):+.3f}")
print("\n".join(out)); open(OUT + ".txt", "w").write("\n".join(out) + "\n")

"""The repo's main model rebuilt from committed files and free data, with the 12-month strength / volume filters on the 4% rule.
usage: model.py <midas6 checkout> <in.pkl> [btc.csv]   Missing versus the full model: the bull call sleeve (4% weight; needs option chains)."""
import sys, os, pickle, numpy as np, pandas as pd
MI, IN = sys.argv[1:3]; I = pickle.load(open(IN, "rb")); D = I["days"]; K = "A+3D take 4x, wait"
E = pd.read_csv(MI + "/backend/_stack_equity.csv", index_col=0, parse_dates=True)[K]; sr0 = E.pct_change().fillna(0)
ix = E.index[1:]; n = len(ix); IS = np.asarray(ix < "2024-01-01"); al = lambda s: s.reindex(ix).fillna(0).values
bill = I["bill"].shift().reindex(ix, method="ffill").values / 100 / 252
q = I["q"]; r5 = q.pct_change().rolling(5).std() * 252 ** .5; g = np.where((r5 > .35).shift(1).reindex(ix).fillna(False), .5, 1.)
rt = (I["vix"] / I["vix3m"]).dropna().shift(1); GM = np.where(rt.reindex(ix.union(rt.index)).ffill().reindex(ix) > 1.05, .5, 1.)
P = pd.concat([I["P"], I["T3"]]).sort_values("d_in", kind="stable").reset_index(drop=True); P = P[P.d_out <= ix[-1]].reset_index(drop=True); t3 = P.t3.values.astype(bool)
i0 = ix.searchsorted(P.d_in); L = np.array([len(p) for p in P.p]); i1 = i0 + L - 1; keepable = i1 < n
def slots(on, cap):                                      # first come first served; a slot frees after its exit day
    k, op = np.zeros(len(P), bool), []
    for i in range(len(P)):
        op = [x for x in op if x > i0[i]]
        if on[i] and len(op) < cap: k[i] = True; op.append(i1[i])
    return k
LATE = 0    # 1 = book each trade a session late, as the repo's mat() does
def leg(on, z=None):                                     # shares overlay: at most 20 trades, 5% each at weight 1
    k = slots(on, 20); O, N = np.zeros(n), np.zeros(n)
    for i in np.flatnonzero(k & keepable): m = 1 if z is None else z[i]; a, b = i0[i] + LATE, i1[i] + 1 + LATE; h = max(0, min(b, n) - a); O[a:b] += .05 * m * np.diff(np.r_[1., P.p[i]])[:h]; N[a:b] += m / 20
    return O - N * bill, N, int(k.sum())
def swing5(on):                                          # the 30% swing sleeve inside the stack: 5 slots, 4% trades only, 10 bp a side
    R, N, op = np.zeros(n), np.zeros(n), []
    for i in np.flatnonzero(on & ~t3 & keepable):
        op = [x for x in op if x >= i0[i]]
        if len(op) >= 5: continue
        op.append(i1[i]); p = np.array(P.p[i]); p[-1] = 1 + P.r[i]; v = np.r_[1., p * .999]; v[-1] *= .999; R[i0[i]:i1[i] + 1] += (v[1:] / v[:-1] - 1) / 5; N[i0[i]:i1[i] + 1] += .2
    return R, N
B = pd.read_csv(MI + "/engine/reports/buyback_authsize_rows.csv", parse_dates=["filed"]); B = B[(B.sz >= .05) & (B.mcap >= 1e9)].dropna(subset=["oc"])
al_ = D[np.minimum(D.searchsorted(B.filed) + 1, len(D) - 1)]; bb = (B.oc + (I["spy"] / I["spyo"] - 1).reindex(al_).values - .001).groupby(al_).mean(); bb = al(bb)
btc = None
if len(sys.argv) > 3:
    z = pd.read_csv(sys.argv[3], index_col=0, parse_dates=True); px = I["btc"]; idx = px.index; r = px.pct_change().fillna(0); z = z.reindex(idx).ffill().fillna(0); on = (q > q.rolling(200).mean()).reindex(idx, method="ffill").fillna(False)
    us = lambda x: al((1 + x).cumprod().reindex(ix, method="ffill").pct_change()); btc = []
    for s in (z.A * on / 1.5, z.A / 1.5, z["D"]): p = s.shift(2).fillna(0); a = p.reindex(ix, method="ffill").fillna(0).values; btc.append((us(p * r - p.diff().abs().fillna(0) * .003) - a * bill, a))
W1 = dict(shares=.86, bb=.24, bg=.20, bs=.20, bc=.44)
def stackG(on): R, N = swing5(on); return g * ((1 - .3 * N) * al(sr0) + .3 * R) - g * bill
def model(on_leg, on_stack, z=None, w=W1, gate=GM):
    O, N, c = leg(on_leg, z); cols = [(w["shares"], O, N), (w["bb"], bb, (bb != 0) * 1.)] + ([] if btc is None else [(w[k], *b) for k, b in zip(("bg", "bs", "bc"), btc)])
    u = sum(a * N_ for a, _, N_ in cols) * gate; kk = np.minimum(1, 1 / np.maximum(u, 1e-9)); s = np.clip(1 - u, 0, 1)
    return kk * gate * sum(a * O_ for a, O_, _ in cols) + s * stackG(on_stack) - np.abs(np.diff(s, prepend=s[0])) * 2e-4, c, N.mean(), u.max()
sh = lambda e: e.mean() / e.std() * 252 ** .5
def dd(x): c = np.cumprod(1 + x); return (c / np.maximum.accumulate(np.maximum(c, 1)) - 1).min() * 100
cg = lambda x: (np.prod(1 + x) ** (252 / len(x)) - 1) * 100
def st(e):
    x = e + bill; keep = np.argsort(e)[:-10]
    return [f for m in (slice(None), IS, ~IS) for f in (cg(x[m]), sh(e[m]), dd(x[m]))] + [cg(x[keep]), sh(e[keep])]
def show(lab, e, note=""): s = st(e); print("%-46s %5.1f %4.2f %5.1f | %5.1f %4.2f %5.1f | %5.1f %4.2f %5.1f | %5.1f %4.2f %s" % (lab, *s, note)); return s
ALL = np.ones(len(P), bool); S = (P.rs12 >= .5).values; V = (P.vr >= 1.3).values
if __name__ == "__main__":
    print("days %s to %s, trades %d (3%%-day %d)" % (ix[0].date(), ix[-1].date(), len(P), t3.sum())); print(" " * 46, "all CAGR/Sharpe/DD | 2020-23 | 2024-26 | without 10 best days")
    print("SLEEVE CHECKS: rebuilt, then the repo's own mix_unlevered.txt numbers"); O, N, c = leg(ALL)
    for lab, e, ref in [("stack sleeve", stackG(ALL), "42.1 / IS 42.9 -7.0 / OOS 41.1 -9.3"), ("shares sleeve", O, "8.5 / 9.7 -7.2 / 7.0 -3.9"), ("buyback sleeve", bb, "22.1 / 18.0 -33.1 / 27.5 -17.0")] + ([] if btc is None else [("btc gated", btc[0][0], "29.5 / 44.0 / 12.9"), ("btc sleeve", btc[1][0], "32.1 / 48.8 / 13.3"), ("btc capitulation", btc[2][0], "10.1 / 12.8 / 6.8")]): show(lab, e, "| repo " + ref)
    LATE = 1; show("shares sleeve, booked as the repo does", leg(ALL)[0], "| repo 8.5 / 9.7 -7.2 / 7.0 -3.9"); show("MODEL, live rule, booked as the repo does", model(ALL, ALL)[0]); LATE = 0
    show("MODEL, live rule", model(ALL, ALL)[0], "| repo 69.2 2.99 -13.0 / 79.0 3.10 / 57.4 2.84")

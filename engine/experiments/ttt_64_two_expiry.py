"""Item 64, when does the two-expiry variance estimate add information beyond the first straddle (QQQ, SPY replication; 16:15
EOD chains; index proxy for the earnings version). One observation per week (last session): front = expiry closest to 7 DTE
(3-12), back = the next expiry at least 5 days later. ATM total variance w = IV(K=S)^2 * T, IV interpolated linearly in strike
between the OTM put just below and OTM call just above S. Forward variance f = (w2 - w1) / (T2 - T1); 'event' (excess front)
variance e = w1 - f * T1 (what the two-expiry method attributes to an event inside the front window). Target: realized
variance from the observation close to the front expiry close (sum of squared daily log returns). Model A: RV = a + b w1;
model B: + c e. OLS with White SE fitted per half (IS 2020-23, OOS 2024+): pass needs c same sign, |t| > 2 in both and q < 0.10.
Also out-of-sample: fit A and B on IS, MSE ratio B/A on OOS. Reliability splits: large |e|/w1 > 0.3 vs small (a back-front gap
  split carries little: back expiries sit 5-8 days after the front; distribution printed), calendar
inverted (w2/T2 < w1/T1) vs normal.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_64_two_expiry.py
shortcut: index options carry no scheduled single-name event, so e is mostly term-structure noise plus macro events (CPI/FOMC
  weeks); the earnings version needs single-stock chains around announcements (not cached). Squared daily close-to-close
  returns are a noisy RV target (no intraday RV), which lowers power equally for A and B."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, judge, write, fmt, IS, OOS


def atm_w(g, S):
    """total ATM variance of one (date, expiry) from OTM IVs bracketing S."""
    p = g[(g.right == "P") & (g.strike <= S)].sort_values("strike"); c = g[(g.right == "C") & (g.strike >= S)].sort_values("strike")
    if not len(p) or not len(c):
        return np.nan
    a, b = p.iloc[-1], c.iloc[0]
    iv = a.iv if b.strike == a.strike else a.iv + (b.iv - a.iv) * (S - a.strike) / (b.strike - a.strike)
    return iv ** 2 * a["T"]


def ols(y, X):
    X = np.column_stack([np.ones(len(X)), X]); b = np.linalg.lstsq(X, y, rcond=None)[0]; u = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * u ** 2) @ X @ XtXi
    return b, b / np.sqrt(np.diag(V))


def obs(tk):
    C = chain(tk); B = spot(tk); lr = np.log(B.close).diff()
    c = C[C.ok & C.iv.notna()]
    wk = c.groupby(c.date.dt.to_period("W")).date.max().values
    out = []
    for d in wk:
        g = c[c.date == d]; S = g.S.iloc[0]
        ex = np.sort(g.expiration.unique()); dte = (ex - np.datetime64(d)) / np.timedelta64(1, "D")
        f = [e for e, t in zip(ex, dte) if 3 <= t <= 12]
        if not f:
            continue
        e1 = min(f, key=lambda e: abs((e - np.datetime64(d)) / np.timedelta64(1, "D") - 7))
        bk = [e for e in ex if (e - e1) / np.timedelta64(1, "D") >= 5]
        if not bk or pd.Timestamp(e1) > B.index[-1]:
            continue
        e2 = bk[0]; g1, g2 = g[g.expiration == e1], g[g.expiration == e2]
        w1, w2 = atm_w(g1, S), atm_w(g2, S); T1, T2 = g1["T"].iloc[0], g2["T"].iloc[0]
        rv = (lr[(lr.index > d) & (lr.index <= pd.Timestamp(e1))] ** 2).sum()
        out.append(dict(date=d, w1=w1, w2=w2, T1=T1, T2=T2, gap=(e2 - e1) / np.timedelta64(1, "D"), rv=rv))
    P = pd.DataFrame(out).dropna().set_index("date")
    P["f"] = (P.w2 - P.w1) / (P.T2 - P.T1); P["e"] = P.w1 - P.f * P.T1
    P["inv"] = P.w2 / P.T2 < P.w1 / P.T1
    return P


rows, txt = [], []
for tk in ("QQQ", "SPY"):
    P = obs(tk)
    txt.append(f"{tk}: weeks {len(P)}, front IV median {100 * np.sqrt(P.w1 / P.T1).median():.1f}%, e/w1 median {(P.e / P.w1).median():.2f} "
               f"(q10 {(P.e / P.w1).quantile(.1):.2f}, q90 {(P.e / P.w1).quantile(.9):.2f}), inverted calendars {100 * P.inv.mean():.1f}%, "
               f"realized/implied front variance median {(P.rv / P.w1).median():.2f}; back-front gap days: {P.gap.value_counts().sort_index().to_dict()}")
    for lab, m in (("all", P.index == P.index), ("|e|/w1>0.3", (P.e / P.w1).abs() > .3), ("|e|/w1<=0.3", (P.e / P.w1).abs() <= .3), ("inverted", P.inv), ("normal", ~P.inv)):
        x = P[m]; o = dict(test=f"{tk} {lab}: coef on e (B: rv ~ w1 + e)")
        for h, (a, b) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
            s = x[a:b]
            if len(s) < 20:
                o[f"m_{h}"], o[f"t_{h}"], o[f"n_{h}"] = np.nan, np.nan, len(s); continue
            bb, tt = ols(s.rv.values, s[["w1", "e"]].values)
            o[f"m_{h}"], o[f"t_{h}"], o[f"n_{h}"] = bb[2], tt[2], len(s)
        rows.append(o)
    i, oo = P[:IS[1]], P[OOS[0]:]
    bA, _ = ols(i.rv.values, i[["w1"]].values); bB, _ = ols(i.rv.values, i[["w1", "e"]].values)
    mA = ((oo.rv - bA[0] - bA[1] * oo.w1) ** 2).mean(); mB = ((oo.rv - bB[0] - bB[1] * oo.w1 - bB[2] * oo.e) ** 2).mean()
    bI, tI = ols(i.rv.values, i[["w1"]].values)
    txt.append(f"{tk} IS fit A: rv = {bA[0]:.2e} + {bA[1]:.2f} w1 (t {tI[1]:.1f}); B adds c = {bB[2]:.2f}; OOS MSE B/A {mB / mA:.3f} "
               f"({'B better' if mB < mA else 'B worse'} out of sample)\n")
R = judge(rows)
body = "\n".join(txt) + "\n\n## Tests (coefficient on the two-expiry excess variance, White t per half; BH across all rows)\n\n" + fmt(R) + "\n"
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_64_two_expiry", __doc__, body)

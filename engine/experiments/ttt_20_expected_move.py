"""Item 20, expected move exhaustion (QQQ, SPY replication). Freeze the implied 1-SD move at the first session of each week:
em = ATM IV (mean of call and put BS IV at the strike nearest spot, 16:15 EOD) * sqrt(T) to that week's last listed expiry
(the Friday weekly). Early approach = the daily high/low touches S0*(1 +- k*em) on session 2 or 3 of the week (k 0.75, 1.0).
From the touch session's close to the expiry close, measure: continuation (signed return in the touch direction, in em units),
realized vol of the remaining sessions / frozen IV (expansion or contraction), finishing beyond the frozen boundary on the touch
side minus the probability the frozen IV gives it from the touch close (exhaustion = negative), and the
next week's ATM IV / frozen IV. Touch weeks vs non-touch weeks (same sessions) by Welch t; continuation vs 0. Down touches are the
wheel's case (0.20-delta 7-DTE put: is the early drop a reason to stand aside or to sell richer premium?).
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_20_expected_move.py
shortcut: touch uses the daily high/low (intraday path), reference price is that session's close, so the touch-day overshoot is
  excluded from the continuation measure; weeks are the observations (QQQ and SPY are the same market, SPY is a replication)."""
import numpy as np, pandas as pd
from statistics import NormalDist
ND = NormalDist()
from engine.experiments._chain_common import chain, spot, split_row, judge, tails_split, write, fmt, IS, OOS


def atm_iv(C):
    """per (date, expiration): ATM IV at the strike nearest spot with both sides quoted."""
    c = C[C.iv.notna()]
    p = c.pivot_table(index=["date", "expiration", "strike"], columns="right", values="iv").dropna().reset_index()
    p["S"] = p.date.map(C.drop_duplicates("date").set_index("date").S)
    p["dist"] = (p.strike - p.S).abs()
    p = p.loc[p.groupby(["date", "expiration"]).dist.idxmin()]
    return p.assign(iv=(p.C + p.P) / 2).set_index(["date", "expiration"]).iv


def weeks(tk):
    C = chain(tk); B = spot(tk); iv = atm_iv(C)
    days = B.index[B.index >= C.date.min()]
    wk = pd.Series(days, days).groupby(days.to_period("W")).apply(list)
    exps = iv.reset_index()
    rows = []
    for per, ds in wk.items():
        s0 = ds[0]
        cand = exps[(exps.date == s0) & (exps.expiration.dt.to_period("W") == per) & ((exps.expiration - s0).dt.days >= 2)]
        if cand.empty or len(ds) < 4:
            continue
        x = cand.expiration.max()
        if x not in B.index:
            continue
        sig = cand.set_index("expiration").iv[x]; T = ((x - s0).days * 86400 - 900) / (365 * 86400)
        em, S0 = sig * np.sqrt(T), B.close[s0]
        path = B.loc[s0:x]
        nxt = exps[(exps.date > x) & ((exps.expiration - exps.date).dt.days.between(2, 9))]
        iv_next = nxt[nxt.date == nxt.date.min()].sort_values("expiration").iv.iloc[0] if len(nxt) else np.nan
        r = dict(tk=tk, d=s0, x=x, iv0=sig, em=em, S0=S0, iv_next=iv_next / sig - 1,
                 fin=np.log(path.close.iloc[-1] / S0) / em)
        for k in (0.75, 1.0):
            hit, d_, j = 0, 0, None
            for jj in (1, 2):
                if jj >= len(path) - 1:
                    break
                h, l = path.high.iloc[jj], path.low.iloc[jj]
                up, dn = h >= S0 * (1 + k * em), l <= S0 * (1 - k * em)
                if up or dn:
                    hit, d_, j = 1, (1 if up and not dn else -1 if dn and not up else np.sign(path.close.iloc[jj] - S0)), jj
                    break
            ref = j if hit else 2                                         # non-touch weeks: measured from session 3 close
            rest = path.close.iloc[ref:]
            lr = np.log(rest).diff().dropna()
            r[f"hit{k}"], r[f"dir{k}"] = hit, d_
            r[f"cont{k}"] = d_ * np.log(rest.iloc[-1] / rest.iloc[0]) / em if hit else np.log(rest.iloc[-1] / rest.iloc[0]) / em
            r[f"rvr{k}"] = (np.sqrt((lr ** 2).mean() * 252) / sig) if len(lr) else np.nan
            r[f"beyond{k}"] = float(abs(r["fin"]) > 1)
            if hit:                                                       # same-side finish beyond the frozen 1 em minus its
                Tr = (x - path.index[j]).days / 365                       # probability under the frozen IV from the touch close
                z = d_ * np.log(S0 * np.exp(d_ * em) / rest.iloc[0]) / (sig * np.sqrt(Tr))
                r[f"bex{k}"] = float(d_ * r["fin"] > 1) - (1 - ND.cdf(z))
        rows.append(r)
    return pd.DataFrame(rows)


def welch(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 3 or len(b) < 3:
        return np.nan, np.nan
    d = a.mean() - b.mean()
    return d, d / np.sqrt(a.var() / len(a) + b.var() / len(b))


W = pd.concat([weeks(t) for t in ("QQQ", "SPY")], ignore_index=True)
rows, tab = [], []
for tk in ("QQQ", "SPY"):
    for k in (0.75, 1.0):
        w = W[W.tk == tk]
        for dname, dv in (("down", -1), ("up", 1)):
            ev = w[(w[f"hit{k}"] == 1) & (w[f"dir{k}"] == dv)]
            r = split_row(f"{tk} k{k} {dname} continuation (em units)", ev.set_index("d")[f"cont{k}"], cluster=None)
            rows.append(r)
            rows.append(split_row(f"{tk} k{k} {dname} same-side finish beyond 1 em - frozen-IV prob", ev.set_index("d")[f"bex{k}"], cluster=None))
            for col, lab in ((f"rvr{k}", "RV rest / IV0"), ("iv_next", "next-week IV / IV0 - 1")):
                o = dict(test=f"{tk} k{k} {dname} {lab}: touch - no touch")
                for h, (a, b) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
                    sub = w[(w.d >= a) & (w.d <= b)]
                    o[f"m_{h}"], o[f"t_{h}"] = welch(sub[(sub[f"hit{k}"] == 1) & (sub[f"dir{k}"] == dv)][col], sub[sub[f"hit{k}"] == 0][col])
                    o[f"n_{h}"] = int(((sub[f"hit{k}"] == 1) & (sub[f"dir{k}"] == dv)).sum())
                rows.append(o)
        tab.append(f"{tk} k{k}: weeks {len(w)}, touch down {int(((w[f'hit{k}'] == 1) & (w[f'dir{k}'] == -1)).sum())}, up "
                   f"{int(((w[f'hit{k}'] == 1) & (w[f'dir{k}'] == 1)).sum())}; no-touch weeks RV rest/IV0 median {w[w[f'hit{k}'] == 0][f'rvr{k}'].median():.2f}, "
                   f"finish beyond 1 em {100 * w[w[f'hit{k}'] == 0][f'beyond{k}'].mean():.0f}% (touch weeks {100 * w[w[f'hit{k}'] == 1][f'beyond{k}'].mean():.0f}%)")
R = judge(rows)
q = W[W.tk == "QQQ"]
dn = q[(q["hit0.75"] == 1) & (q["dir0.75"] == -1)].set_index("d")["cont0.75"]
body = ("Weeks with a frozen weekly-expiry implied move: QQQ %d, SPY %d (%s..%s). Median frozen em: QQQ %.2f%%.\n\n" % (
    (W.tk == "QQQ").sum(), (W.tk == "SPY").sum(), W.d.min().date(), W.d.max().date(), 100 * q.em.median()) +
    "\n".join(tab) + "\n\n## Tests (continuation vs 0; others touch-week minus no-touch-week, Welch t; BH across all rows)\n\n" + fmt(R) +
    "\n\n## Tails: QQQ down-touch (k 0.75) continuation, em units (positive = kept falling)\n\n```\n" + tails_split(dn).to_string() + "\n```\n")
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_20_expected_move", __doc__, body)

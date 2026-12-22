"""Item 66, volatility signal sensitivity to quote density (QQQ, SPY replication; 16:15 EOD chains). Same session, same quotes,
fewer contracts: the wheel's IV inputs computed from (a) every valid strike, (b) the $5 grid only (strikes divisible by 5, what
a coarse snapshot or a strike-limited request returns), (c) a random half of the strikes (seeded). Signals: ~7-DTE ATM IV
(linear in strike between the OTM put below and the OTM call above S), the 0.20-delta put's IV, the 0.20-delta put strike, and
two decisions built on them: IV z-score (vs trailing 60 sessions of the same estimator) > 1, and IV / RV20 > 1.2. Reported:
signal difference thin - full (vol pts), decision flip rate, strike change rate. Session-clustered t of the difference
(week clusters), IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_66_quote_density.py
shortcut: thinning is applied to an EOD snapshot that is already synchronized (16:15); the 'market did not change' premise
  is exact here, so any difference is the estimator's, not the market's."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, split_row, judge, write, fmt


def signals(c, S):
    """per-session ATM IV, 0.20-delta put IV and strike from one session's ~7-DTE OTM quotes."""
    p = c[(c.right == "P") & (c.strike <= S)]; q = c[(c.right == "C") & (c.strike >= S)]
    if not len(p) or not len(q):
        return np.nan, np.nan, np.nan
    a, b = p.loc[p.strike.idxmax()], q.loc[q.strike.idxmin()]
    atm = a.iv if a.strike == b.strike else a.iv + (b.iv - a.iv) * (S - a.strike) / (b.strike - a.strike)
    k = p.loc[(p.delta.abs() - .2).abs().idxmin()]
    return atm, k.iv, k.strike


def study(tk):
    C = chain(tk); B = spot(tk)
    c = C[C.ok & C.iv.notna() & C.dte.between(3, 12)].copy()
    c["dd"] = (c.dte - 7).abs(); c = c[c.dd == c.groupby("date").dd.transform("min")]
    rng = np.random.default_rng(66)
    ks = c[["date", "strike"]].drop_duplicates(); ks["keep"] = rng.random(len(ks)) < .5
    c = c.merge(ks, on=["date", "strike"])
    out = []
    for d, g in c.groupby("date"):
        S = g.S.iloc[0]
        o = dict(date=d)
        for lab, h in (("full", g), ("grid5", g[np.isclose(g.strike % 5, 0)]), ("half", g[g.keep])):
            o[f"atm_{lab}"], o[f"p20_{lab}"], o[f"k_{lab}"] = signals(h, S)
        out.append(o)
    X = pd.DataFrame(out).set_index("date")
    rv = np.log(B.close).diff().rolling(20).std() * np.sqrt(252)
    for lab in ("full", "grid5", "half"):
        z = (X[f"atm_{lab}"] - X[f"atm_{lab}"].rolling(60, min_periods=40).mean().shift(1)) / X[f"atm_{lab}"].rolling(60, min_periods=40).std().shift(1)
        X[f"zsig_{lab}"] = (z > 1).where(z.notna()); X[f"vrp_{lab}"] = (X[f"atm_{lab}"] / rv.reindex(X.index) > 1.2).where(rv.reindex(X.index).notna())
    return X


rows, txt = [], []
for tk in ("QQQ", "SPY"):
    X = study(tk)
    for lab in ("grid5", "half"):
        ok = X[f"atm_{lab}"].notna() & X.atm_full.notna()
        d_atm = 100 * (X[f"atm_{lab}"] - X.atm_full)[ok]; d_p = 100 * (X[f"p20_{lab}"] - X.p20_full)[ok]
        fz = (X[f"zsig_{lab}"] != X.zsig_full)[X.zsig_full.notna() & X[f"zsig_{lab}"].notna()]
        fv = (X[f"vrp_{lab}"] != X.vrp_full)[X.vrp_full.notna() & X[f"vrp_{lab}"].notna()]
        kc = (X[f"k_{lab}"] != X.k_full)[ok]
        txt.append(f"{tk} {lab} vs full: sessions {int(ok.sum())} (thin chain unusable {100 * (1 - ok.mean()):.1f}%); ATM IV diff median "
                   f"{d_atm.median():.2f} vp, |diff| q90 {d_atm.abs().quantile(.9):.2f}, max {d_atm.abs().max():.2f}; 0.20-delta put IV |diff| q90 "
                   f"{d_p.abs().quantile(.9):.2f} vp; 0.20-delta strike changes {100 * kc.mean():.1f}%; z>1 decision flips {100 * fz.mean():.1f}% "
                   f"(of {int(X.zsig_full.sum())} full-chain signal days), IV/RV>1.2 flips {100 * fv.mean():.1f}%")
        rows.append(split_row(f"{tk} {lab}: ATM IV thin - full (vp)", d_atm))
        rows.append(split_row(f"{tk} {lab}: |ATM IV thin - full| (vp)", d_atm.abs()))
        rows.append(split_row(f"{tk} {lab}: z>1 decision flip rate", fz.astype(float)))
        rows.append(split_row(f"{tk} {lab}: 0.20-delta strike change rate", kc.astype(float)))
    txt.append("")
R = judge(rows)
body = "\n".join(txt) + "\n\n## Tests (week-clustered; BH across all rows)\n\n" + fmt(R) + "\n"
body += ("\n**Verdict:** rate and |diff| rows are non-negative by construction, so their 'pass' only says the effect is nonzero; "
         "the size is what matters (see the lines above). Signed ATM IV bias " +
         ("passes: " + "; ".join(R[R.test.str.contains(r"ATM IV thin - full \(vp\)", regex=True) & R["pass"]].test)
          if (R.test.str.contains(r"ATM IV thin - full \(vp\)", regex=True) & R["pass"]).any() else "passes in no row") + ".\n")
write("ttt_66_quote_density", __doc__, body)

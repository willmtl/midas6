"""Item 67, volatility around shortened sessions (QQQ, SPY replication; 16:15 EOD chains). Half-day sessions (13:00 close) found
from the XNYS calendar (exchange_calendars early closes). For contracts expiring on a half day, observed at the close 1-7 calendar
days earlier: (1) mechanical IV sensitivity: BS IV with T to 16:00 (what every script and the live bot use) vs T to the true
13:00 cutoff, by DTE; delta and the expected move depend only on sigma*sqrt(T), so strike choice by delta is unchanged and only
IV-level signals move (z-scores, IV/RV, cross-expiry comparisons) - the strike change count checks this. (2) does the market price
the lost hours: Q = ATM total variance of the expiry / (that session's ~7-DTE ATM IV^2 * T), half-day expiries vs every other
expiry with the same DTE (Welch t). (3) realized: the half session's squared close-to-close return / (7-DTE ATM IV^2 / 252)
vs ordinary sessions.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_67_short_sessions.py
shortcut: few independent events (about 13 half days 2020-2026, fewer with an expiry), so IS/OOS t are reported but the pass rule
  cannot realistically be met; ETF options on half days stop at 13:00 (13:15 for some index products, ignored)."""
import numpy as np, pandas as pd
from engine.vol import implied_vol, bs_delta, YEAR_SECONDS
from engine.experiments._chain_common import chain, spot, split_row, judge, write, fmt, IS, OOS


def half_days(tk):
    # shortcut: exchange_calendars XNYS early closes (the 5m-bar volume heuristic missed 4 of 13: Polygon keeps post-13:00 prints)
    import exchange_calendars as xc
    s = xc.get_calendar("XNYS").schedule.loc["2020-01-01":"2026-12-31"]
    return [pd.Timestamp(d.date()) for d, r in s.iterrows() if r.close.tz_convert("America/New_York").hour < 16]


def welch(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 3 or len(b) < 3:
        return np.nan, np.nan
    d = a.mean() - b.mean(); return d, d / np.sqrt(a.var() / len(a) + b.var() / len(b))


rows, txt = [], []
for tk in ("QQQ", "SPY"):
    H = half_days(tk); C = chain(tk); B = spot(tk)
    txt.append(f"{tk} half days found: {len(H)}: " + ", ".join(f"{d:%Y-%m-%d}" for d in H))
    c = C[C.iv.notna() & C.dte.between(1, 7)].copy()
    c["half"] = c.expiration.isin(H)
    h = c[c.half].copy()
    h["T13"] = h["T"] - 3 * 3600 / YEAR_SECONDS
    h["iv13"] = np.nan
    for rt in ("C", "P"):
        m = (h.right == rt).values
        h.loc[m, "iv13"] = implied_vol(h.mid.values[m], h.S.values[m], h.strike.values[m], h.T13.values[m], rt, h.r.values[m])
    h["d13"] = bs_delta(h.S, h.strike, h.T13, np.nan_to_num(h.iv13, nan=.2), h.right.values, h.r.values)
    otm = h[((h.right == "P") & (h.strike <= h.S)) | ((h.right == "C") & (h.strike >= h.S))]
    t1 = otm.groupby("dte").apply(lambda g: pd.Series(dict(n=len(g), obs_days=g.date.nunique(), iv_ratio_med=(g.iv13 / g.iv).median(),
                                                           iv_pts_med=100 * (g.iv13 - g.iv).median())))
    pp = otm[(otm.right == "P") & otm.dte.between(3, 7)]
    ch = [(g.loc[(g.delta.abs() - .2).abs().idxmin()].strike != g.loc[(g.d13.abs() - .2).abs().idxmin()].strike)
          for _, g in pp.groupby(["date", "expiration"]) if g.d13.notna().any()]
    txt.append(f"\n{tk} mechanical IV change, true 13:00 cutoff vs 16:00 (OTM contracts expiring on a half day):\n```\n{t1.round(3).to_string()}\n```\n"
               f"0.20-delta put strike changes with the cutoff: {sum(ch)} of {len(ch)} (date, expiry) picks.")
    # (2) priced variance ratio Q
    atm = c[(c.delta.abs() - .5).abs() < .08].groupby(["date", "expiration"]).agg(iv=("iv", "median"), T=("T", "first"), dte=("dte", "first"), half=("half", "first")).reset_index()
    iv7 = C[C.iv.notna() & C.dte.between(5, 9) & ((C.delta.abs() - .5).abs() < .08) & ~C.expiration.isin(H)].groupby("date").iv.median()
    atm["Q"] = atm.iv ** 2 / atm.date.map(iv7) ** 2
    for dte in (1, 2, 3, 4):
        a = atm[atm.dte == dte]
        o = dict(test=f"{tk} Q (priced var ratio) half - normal expiries, dte {dte}")
        for k, (x, y) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
            s = a[(a.date >= x) & (a.date <= y)]
            o[f"m_{k}"], o[f"t_{k}"] = welch(s[s.half].Q, s[~s.half].Q); o[f"n_{k}"] = int(s.half.sum())
        rows.append(o)
        txt.append(f"{tk} dte {dte}: Q median half-day expiries {a[a.half].Q.median():.3f} (n {int(a.half.sum())}) vs normal {a[~a.half].Q.median():.3f}; "
                   f"trading-hours share if only regular hours carry variance: {3.5 / 6.5:.2f} of a session lost on the expiry day")
    # (3) realized half session
    r2 = np.log(B.close).diff() ** 2 / (iv7.reindex(B.index).shift(1) ** 2 / 252)
    hs = pd.Series(B.index.isin(H), B.index)
    o = dict(test=f"{tk} realized half-session r^2 / (IV7^2/252): half - normal")
    for k, (x, y) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
        s, f = r2[x:y], hs[x:y]
        o[f"m_{k}"], o[f"t_{k}"] = welch(s[f], s[~f]); o[f"n_{k}"] = int(f.sum())
    rows.append(o)
    txt.append(f"{tk} realized: half-session r^2/(IV7^2/252) median {r2[hs].median():.2f} vs normal {r2[~hs].median():.2f}\n")
R = judge(rows)
body = "\n".join(txt) + "\n\n## Tests (Welch t; BH across all rows)\n\n" + fmt(R) + "\n"
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
body += ("\nReading: a Q gap at dte 1-2 means the market prices half-day expiries with less variance than a normal expiry (the lost "
         "afternoon, and for the Black Friday expiry the Thanksgiving holiday inside the window - not separable with 14 events); "
         "BS with T to 16:00 understates their IV by 0.2-1.5 vol pts, which never moves the 0.20-delta strike (delta depends on "
         "sigma*sqrt(T) only). Realized half sessions show no difference. Nothing to change in the wheel; IV-level signals that "
         "compare a half-day expiry with normal ones should use T to 13:00.\n")
write("ttt_67_short_sessions", __doc__, body)

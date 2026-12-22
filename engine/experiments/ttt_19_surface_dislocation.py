"""Item 19, volatility surface dislocation on the 16:15 EOD QQQ/SPY chains (the closing NBBO of every contract is one
synchronized snapshot). Per (session, expiry 2-45 DTE, OTM side), contracts with equally spaced neighbours K-h, K+h:
residual = IV(K) - mean(IV(K-h), IV(K+h)) (strike-convexity outlier). Rich = residual >= +thr, cheap = <= -thr (thr 2, 4 vol pts).
Trade the outlier against its wings for one session: rich -> sell 1 K at the bid, buy 1/2 of each wing at the ask, close next
session buying K at the ask and selling the wings at the bid; cheap -> the mirror. P&L per trade in $ per share, fees 0.65 per
contract (2 contracts-equivalent per leg pair, 4 round trip), also mid-to-mid (no spread) to separate normalization from cost.
Plus the hard check: executable butterfly arbitrage 2*bid(K) > ask(K-h) + ask(K+h) + fees. Normalization = next-session
residual / today's. Session-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_19_surface_dislocation.py
shortcut: strike neighbours on the same expiry only (expiry neighbours have different T and events); one session holding,
  no delta hedge (the 1 : -1/2 : -1/2 fly is near delta-neutral for equal spacing); 16:15 quotes are wider than intraday ones,
  so executable results are conservative, but synchronized intraday quotes would be needed for an intraday version."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, split_row, judge, tails_split, write, fmt, FEE


def study(tk):
    C = chain(tk)
    c = C[C.ok & C.iv.notna() & C.dte.between(2, 45) & (((C.right == "P") & (C.strike <= C.S)) | ((C.right == "C") & (C.strike >= C.S)))]
    c = c.sort_values(["date", "expiration", "right", "strike"]).reset_index(drop=True)
    g = c.groupby(["date", "expiration", "right"], sort=False)
    for s, lab in ((1, "lo"), (-1, "hi")):
        for col in ("strike", "iv", "bid", "ask", "mid"):
            c[f"{col}_{lab}"] = g[col].shift(s)
    c = c[np.isclose(c.strike - c.strike_lo, c.strike_hi - c.strike) & c.iv_lo.notna() & c.iv_hi.notna()].copy()
    c["res"] = c.iv - (c.iv_lo + c.iv_hi) / 2
    c["arb"] = 2 * c.bid - c.ask_lo - c.ask_hi - 4 * FEE / 100
    days = np.sort(c.date.unique()); nxt = dict(zip(days[:-1], days[1:]))
    key = ["expiration", "right", "strike"]
    n = C[C.ok].set_index(["date"] + key)[["bid", "ask", "mid", "iv"]]
    for lab, k in (("", "strike"), ("_lo", "strike_lo"), ("_hi", "strike_hi")):
        idx = pd.MultiIndex.from_arrays([c.date.map(nxt), c.expiration, c.right, c[k]])
        x = n.reindex(idx)
        for col in ("bid", "ask", "mid", "iv"):
            c[f"n{col}{lab}"] = x[col].values
    c["nres"] = c.niv - (c.niv_lo + c.niv_hi) / 2
    sgn = np.sign(c.res)
    # rich (sgn +1): short K, long half wings. Enter: +bid K - .5 ask_lo - .5 ask_hi; exit: -ask K + .5 bid_lo + .5 bid_hi
    exe_r = (c.bid - .5 * c.ask_lo - .5 * c.ask_hi) + (-c.nask + .5 * c.nbid_lo + .5 * c.nbid_hi)
    exe_c = (-c.ask + .5 * c.bid_lo + .5 * c.bid_hi) + (c.nbid - .5 * c.nask_lo - .5 * c.nask_hi)
    c["exe"] = np.where(sgn > 0, exe_r, exe_c) - 4 * FEE / 100
    c["midpnl"] = sgn * ((c["mid"] - .5 * c.mid_lo - .5 * c.mid_hi) - (c.nmid - .5 * c.nmid_lo - .5 * c.nmid_hi))
    return c


rows, txt = [], []
for tk in ("QQQ", "SPY"):
    c = study(tk)
    a = c[c.arb > 0]
    txt.append(f"{tk}: {len(c)} contract-sessions with equal-spaced neighbours, residual |res| median {100 * c.res.abs().median():.2f} vol pts, "
               f"p99 {100 * c.res.abs().quantile(.99):.1f}; executable fly arbitrage after fees: {len(a)} ({100 * len(a) / len(c):.3f}%), "
               f"median credit ${a.arb.median() if len(a) else 0:.3f}/sh on {a.date.nunique()} sessions; next-session arb persists "
               f"{100 * (2 * a.nbid - a.nask_lo - a.nask_hi - 4 * FEE / 100 > 0).mean() if len(a) else 0:.0f}%")
    for thr in (.02, .04):
        for side, m in (("rich", c.res >= thr), ("cheap", c.res <= -thr)):
            e = c[m & c.nmid.notna() & c.nmid_lo.notna() & c.nmid_hi.notna()]
            for dlab, dm in (("dte<=7", e.dte <= 7), ("dte8-45", e.dte > 7)):
                x = e[dm]
                rows.append(split_row(f"{tk} {side} >= {100 * thr:.0f}vp {dlab} mid P&L $/sh", x.set_index("date").midpnl, cluster="D"))
                rows.append(split_row(f"{tk} {side} >= {100 * thr:.0f}vp {dlab} executable P&L $/sh", x.set_index("date").exe, cluster="D"))
            txt.append(f"{tk} {side} thr {100 * thr:.0f} vol pts: n {len(e)} on {e.date.nunique()} sessions, median next-session residual / "
                       f"today {np.nanmedian(e.nres / e.res):.2f} (share fully reverted, ratio < 0.5: {100 * (e.nres / e.res < .5).mean():.0f}%), "
                       f"median half-spread of K ${((e.ask - e.bid) / 2).median():.3f} vs median mid P&L ${e.midpnl.median():.3f}")
    if tk == "QQQ":
        e = c[(c.res >= .02) & c.nmid.notna() & c.nmid_lo.notna() & c.nmid_hi.notna()]
        txt.append("\nQQQ rich >= 2 vp, mid P&L $/sh tails:\n```\n" + tails_split(e.set_index("date").midpnl).to_string() +
                   "\n```\nexecutable:\n```\n" + tails_split(e.set_index("date").exe).to_string() + "\n```")
R = judge(rows)
body = "\n".join(txt) + "\n\n## Tests (session-clustered mean P&L per outlier trade; BH across all rows)\n\n" + fmt(R) + "\n"
mid, exe = R[R.test.str.contains("mid")], R[R.test.str.contains("executable")]
body += (f"\n**Verdict:** outliers normalize (mid-to-mid P&L > 0 passes in {int((mid['pass'] & (mid.m_all > 0)).sum())}/{len(mid)} rows) "
         f"but are not tradable: executable P&L < 0 passes in {int((exe['pass'] & (exe.m_all < 0)).sum())}/{len(exe)} rows, "
         f"positive in none ({int((exe.m_all > 0).sum())}). The dislocations are the quoted spread, not mispricing; hard fly arbitrage ~0.\n")
write("ttt_19_surface_dislocation", __doc__, body)

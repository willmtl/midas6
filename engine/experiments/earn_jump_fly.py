"""Implied earnings jump from adjacent expiries, iron butterfly only when it looks rich (idea #10, 2026-12-16).
Mega caps AAPL MSFT NVDA AMZN META GOOGL. Entry at the close before the reaction (after-market report: report-day
close; before-market: prior close). ATM IV (call/put mid IV averaged, strike nearest spot) of the first two expiries on
or after the reaction session: sd^2 = (s2^2 T2 - s1^2 T1) / (T2 - T1), J^2 = s1^2 T1 - sd^2 T1, implied move J.
Ratio = J / mean |reaction move| of the prior 8 reports (close to close, adjusted; min 4).
Iron fly on the first expiry: short ATM call + put, long wings nearest ATM -/+ m x J x spot (m 1.0, 1.5); sell at the
bid, buy at the ask. Exit at the reaction-day close at the far side (intrinsic if the expiry is that day), or hold to
expiry at intrinsic. Return = P&L / max risk. Filters: all (blanket control), ratio > 1.0 / 1.2 / 1.5.
Book: 1% of equity at risk per trade, start $208,623, P&L booked at exit, no interest. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -m engine.experiments.earn_jump_fly"""
import os
import numpy as np
import pandas as pd
from engine import data, vol
from engine.run import OUT

NAMES = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
YEARS = range(2020, 2027)
T_ = lambda day, exp: ((exp - day).days) * 86400 / vol.YEAR_SECONDS


def events(tk, sess):
    e = data.earnings(tk)
    e = e[pd.to_datetime(e.report_date) >= "2019-01-01"]
    out = []
    for d, w in zip(pd.to_datetime(e.report_date), e.when):
        j = sess.searchsorted(d)                                     # first session >= report date
        if j >= len(sess) or j == 0:
            continue
        if w == "BeforeMarket":
            out.append((sess[j - 1], sess[j]))
        elif sess[j] == d and j + 1 < len(sess):                     # after market (default): react next session
            out.append((sess[j], sess[j + 1]))
    return sorted(set(out))


def atm_iv(g, S, exp, day, rate=0.0):
    g = g[g.expiration == exp]
    if g.empty:
        return None, None
    k = g.strike.iloc[(g.strike - S).abs().argmin()]
    ivs = []
    for r in "CP":
        q = g[(g.strike == k) & (g.right == r)]
        if len(q) and q.bid.iloc[0] > 0:
            ivs.append(float(vol.implied_vol((q.bid.iloc[0] + q.ask.iloc[0]) / 2, S, k, T_(day, exp), r, rate)))
    ivs = [v for v in ivs if np.isfinite(v)]
    return (np.mean(ivs), k) if ivs else (None, None)


def q(g, exp, k, r):
    m = g[(g.expiration == exp) & (g.strike == k) & (g.right == r)]
    return (float(m.bid.iloc[0]), float(m.ask.iloc[0])) if len(m) else None


rows = []
for tk in NAMES:
    b = data.bars(tk)
    sess, C, A = b.index, b.close, b.adj_close
    # shortcut: newest cached parquet per year, no Theta refetch of the running year (copied cache is a few days old)
    fs = sorted((data.ROOT / "chain_eod" / tk).glob("*.parquet"))
    ch = pd.concat([pd.read_parquet([f for f in fs if f.stem[:4] == str(y)][-1]) for y in YEARS], ignore_index=True)
    ch = ch.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})
    ch = ch[(ch.bid >= 0) & (ch.ask > 0) & (ch.ask >= ch.bid)]
    days = dict(tuple(ch.groupby("date")))
    splits = set(pd.to_datetime(data.splits(tk).execution_date))
    hist = []
    for e0, e1 in events(tk, sess):
        move = A[e1] / A[e0] - 1
        prior = hist[-8:]
        hist.append(abs(move))
        g = days.get(e0)
        if g is None or len(prior) < 4:
            continue
        S = C[e0]
        exps = np.sort(g.expiration[g.expiration >= e1].unique())
        if len(exps) < 2:
            continue
        x1, x2 = pd.Timestamp(exps[0]), pd.Timestamp(exps[1])
        (s1, k0), (s2, _) = atm_iv(g, S, x1, e0), atm_iv(g, S, x2, e0)
        if s1 is None or s2 is None:
            continue
        T1, T2 = T_(e0, x1), T_(e0, x2)
        sd2 = (s2 ** 2 * T2 - s1 ** 2 * T1) / (T2 - T1)
        J2 = s1 ** 2 * T1 - max(sd2, 0) * T1
        if J2 <= 0:
            continue
        J = J2 ** .5
        ratio = J / np.mean(prior)
        xs = sess[sess.searchsorted(x1, "right") - 1]                # expiry settles on its last session's close
        if any(e0 < s <= xs for s in splits):
            continue
        for m in (1.0, 1.5):
            ks = np.sort(g[(g.expiration == x1)].strike.unique())
            ku, kd = ks[np.abs(ks - (k0 + m * J * S)).argmin()], ks[np.abs(ks - (k0 - m * J * S)).argmin()]
            legs = [q(g, x1, k0, "C"), q(g, x1, k0, "P"), q(g, x1, ku, "C"), q(g, x1, kd, "P")]
            if ku <= k0 or kd >= k0 or any(l is None for l in legs):
                continue
            credit = legs[0][0] + legs[1][0] - legs[2][1] - legs[3][1]
            risk = max(ku - k0, k0 - kd) - credit
            if credit <= 0 or risk <= 0:
                continue
            val = lambda P: max(P - k0, 0) + max(k0 - P, 0) - max(P - ku, 0) - max(kd - P, 0)   # liability at intrinsic
            if xs == e1:
                close1 = val(C[e1])
            else:
                g1 = days.get(e1)
                l1 = [q(g1, x1, k, r) for k, r in ((k0, "C"), (k0, "P"), (ku, "C"), (kd, "P"))] if g1 is not None else [None]
                close1 = l1[0][1] + l1[1][1] - l1[2][0] - l1[3][0] if all(l is not None for l in l1) else np.nan
            rows.append(dict(tk=tk, e0=e0, e1=e1, xs=xs, m=m, J=J, ratio=ratio, move=move, credit=credit, risk=risk,
                             r_exit=(credit - close1) / risk,
                             r_hold=(credit - val(C[xs])) / risk if x1 <= sess[-1] else np.nan))   # expiry past the data: not settled

df = pd.DataFrame(rows)
_dst = OUT / "earn_jump_fly.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)


def st(r):
    r = r.dropna()
    return dict(n=len(r), mean=r.mean(), med=r.median(), win=(r > 0).mean(), t=r.mean() / r.std() * len(r) ** .5 if len(r) > 1 else np.nan)


def book(sub, col, start=208_623, risk=0.01):
    sub = sub.dropna(subset=[col]).sort_values("e1")
    idx = pd.bdate_range("2020-01-02", df["xs"].max())
    pnl = pd.Series(0.0, idx)
    eq = start
    for x, grp in sub.groupby("e1" if col == "r_exit" else "xs"):    # same-day trades share the day's equity
        p = (grp[col] * risk * eq).sum(); eq += p; pnl[x] = pnl.get(x, 0) + p
    e = start + pnl.cumsum()
    r = e.pct_change().dropna()
    yrs = (e.index[-1] - e.index[0]).days / 365.25   # bdate index (~261/yr incl. holidays), not 252 sessions
    return dict(cagr=(e.iloc[-1] / start) ** (1 / yrs) - 1, sharpe=r.mean() / r.std() * 252 ** .5 if r.std() else np.nan,
                max_dd=(e / e.cummax() - 1).min())


out = [f"events with a fly: {df.groupby('m').size().to_dict()}; J median {df.J.median():.3f}, ratio median {df.ratio.median():.2f}",
       f"realized |move| / J median {(df.move.abs() / df.J).median():.2f} (below 1 = jump overpriced)"]
for m in (1.0, 1.5):
    d = df[df.m == m]
    for col in ("r_exit", "r_hold"):
        out.append(f"\n== wings {m}x J, {col} (return on max risk) ==")
        res = {}
        for th in (None, 1.0, 1.2, 1.5):
            s = d if th is None else d[d.ratio > th]
            lab = "all" if th is None else f">{th}"
            res[lab] = st(s[col]) | {f"IS {k}": v for k, v in st(s[s.e1 <= "2023-12-31"][col]).items() if k in ("n", "mean", "t")} \
                | {f"OOS {k}": v for k, v in st(s[s.e1 > "2023-12-31"][col]).items() if k in ("n", "mean", "t")} | {f"book {k}": v for k, v in book(s, col).items()}
        out.append(pd.DataFrame(res).T.round(3).to_string())
    for th in (None, 1.2):
        s = d if th is None else d[d.ratio > th]
        lab = "all" if th is None else f">{th}"
        out.append(f"\nwings {m}x, ratio {lab}, r_exit per name / per year (mean, n):")
        out.append(s.groupby("tk").r_exit.agg(["mean", "count"]).round(3).T.to_string())
        out.append(s.groupby(s.e1.dt.year).r_exit.agg(["mean", "count"]).round(3).T.to_string())
d = df[df.m == 1.0]
out.append(f"\ncorr(ratio, r_exit) wings 1.0: {d.ratio.corr(d.r_exit):.3f}; terciles of ratio mean r_exit: "
           f"{d.groupby(pd.qcut(d.ratio, 3, labels=False)).r_exit.mean().round(3).to_dict()}")
txt = "\n".join(out)
print(txt)
(OUT.parent / "reports" / "earn_jump_fly.txt").write_text(txt + "\n") if False else None
_aw_tmp = str("engine/reports/earn_jump_fly.txt") + ".tmp"
open(_aw_tmp, "w").write(txt + "\n")
os.replace(_aw_tmp, "engine/reports/earn_jump_fly.txt")

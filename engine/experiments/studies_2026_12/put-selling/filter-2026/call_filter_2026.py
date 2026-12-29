"""Backtest only (places no orders): QQQ wheel, live rules, with and without the "cheap next-day puts" call filter. Judged on 2026.

RULE, fixed 2026-12-29 before any 2026 result was seen. Do not tune it on this output.
  At each close: ratio = IV of the SPY put nearest 0.16 delta in the next expiry (1-3 sessions away)
                       / IV of the SPY put nearest 0.16 delta in the expiry nearest 7 calendar days (4-11).
  cheap = ratio's percentile over the last 252 sessions (at least 120 known) is below 1/3.
  A call the wheel would signal at that close is not sold. Nothing else changes.
VERDICT on 2026, fixed too:
  INCONCLUSIVE if the filter drops fewer than 3 of the wheel's calls (it dropped 2 in all of 2023-2025, so this is likely). PASS if CAGR and Sharpe are both higher and the worst drop is at most 2 points deeper,
  at mid fills AND at bid/ask fills. Otherwise FAIL.

Run from the midas6 main checkout, where the saved ThetaData prices and API keys are (same setup as engine/experiments/*):
  python call_filter_2026.py              closing quotes, as tested on 2016-2025
  QUOTE=15:50 python call_filter_2026.py  15:50 quotes, a second look (slow if they are not saved yet)
Missing SPY/QQQ prices are fetched and cached by engine.data. Options: --start 2020-03-02 --judge 2026-01-01 --end YYYY-MM-DD"""
import argparse, dataclasses, os, sys
sys.path.insert(0, os.getcwd())
import numpy as np, pandas as pd
from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

DELTA, TOL, CUT, WINDOW, MIN_KNOWN, CAP = 0.16, 0.06, 1 / 3, 252, 120, 200_000


def put_iv(chain, spot, rate, sessions, near):
    """IV per session of the ~16-delta SPY put: next expiry (near) or the one about a week out."""
    c = chain[(chain.right == "P") & (chain.bid > 0) & (chain.ask >= chain.bid)].copy()
    c["S"] = c.date.map(spot); c = c.dropna(subset=["S"]); c = c[(c.strike < c.S) & (c.strike > .7 * c.S)]
    c["cal"] = (c.expiration - c.date).dt.days
    i = sessions.get_indexer(c.date); c["n"] = sessions.searchsorted(c.expiration, side="right") - 1 - i
    # the calendar ends at the last price: count weekdays for expiries beyond it
    late = (c.expiration > sessions[-1]).values
    c.loc[late, "n"] = np.busday_count(c.date[late].values.astype("datetime64[D]"), c.expiration[late].values.astype("datetime64[D]"))
    c = c[(c.n.between(1, 3) if near else c.cal.between(4, 11))]
    c["a"] = c.n if near else (c.cal - 7).abs()
    r = c.date.map(rate).fillna(0).values
    c["iv"] = vol.implied_vol((c.bid + c.ask).values / 2, c.S.values, c.strike.values, c.cal.values / 365, "P", r)
    c = c.dropna(subset=["iv"])
    c["b"] = (np.abs(vol.bs_delta(c.S.values, c.strike.values, c.cal.values / 365, c.iv.values, "P", c.date.map(rate).fillna(0).values)) - DELTA).round(6)
    c["b"] = c.b.abs(); c = c[c.b < TOL]
    return c.sort_values(["date", "a", "b", "cal"]).drop_duplicates("date").set_index("date").iv


def cheap_signal(bt):
    t = bt.t["SPY"]; ch = pd.concat([g for g in t.chain.values()], ignore_index=True); s = pd.DatetimeIndex(t.close.index)
    spot = t.close
    if os.environ.get("QUOTE"):                                # 15:50 quotes need the 15:50 price
        spot = pd.Series({d: g.spot.iloc[0] for d in bt.sessions if (g := t.surface(d, "P", bt.rate[d])) is not None and len(g)})
    r = (put_iv(ch, spot, bt.rate, s, True) / put_iv(ch, spot, bt.rate, s, False)).reindex(s)
    pct = r.rolling(WINDOW, min_periods=MIN_KNOWN).rank(pct=True)
    return pct < CUT, r, pct


def st(e, a=None):
    e = e if a is None else pd.concat([e[e.index < a].iloc[-1:], e[e.index >= a]]); r = e.pct_change().dropna()
    return (100 * ((e.iloc[-1] / e.iloc[0]) ** (252 / len(r)) - 1), r.mean() / r.std() * 252 ** .5, 100 * (e / e.cummax() - 1).min())


def main():
    p = argparse.ArgumentParser(); p.add_argument("--start", default="2020-03-02"); p.add_argument("--judge", default="2026-01-01"); p.add_argument("--end")
    a = p.parse_args(); J = pd.Timestamp(a.judge); show = lambda x: "%6.1f / %5.2f / %6.1f" % x
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), a.start, a.end)
    cheap, ratio, pct = cheap_signal(bt); calls = rules(bt, "QQQ")["down+intra"]; ok = ~earnings_block(bt.sessions)
    cheap = cheap.reindex(calls.index).fillna(False).astype(bool); j = [d for d in bt.sessions if d >= J]
    if len(j) < 60: sys.exit(f"Only {len(j)} sessions from {a.judge}: not enough to judge.")
    have = lambda tk: np.mean([d in bt.t[tk].chain for d in j])
    print(f"Sessions {bt.sessions[0]:%Y-%m-%d} to {bt.sessions[-1]:%Y-%m-%d}; judged from {j[0]:%Y-%m-%d}. Days with quotes there: SPY {have('SPY'):.0%}, QQQ {have('QQQ'):.0%}; "
          f"signal known {pct.reindex(j).notna().mean():.0%}, on {cheap.reindex(j).mean():.0%}. Quotes: {os.environ.get('QUOTE', 'close')}")
    if min(have("SPY"), have("QQQ")) < .95 or pct.reindex(j).notna().mean() < .9:
        sys.exit("STOP: too many days without quotes in the judged period. Fix the data first; no verdict.")
    run = lambda s, fill, sess=None: go(bt, calls & ~s, ok, fill, sess)
    none = pd.Series(False, calls.index); res = {}
    sold = lambda log: {(l[0], float(l[2])) for l in log if l[1] == "sold C" and l[0] >= J}
    q = bt.t["QQQ"].close[bt.sessions[0]:]
    print("\nCAGR % / Sharpe / worst drop %        earlier years              |  judged period")
    pre = lambda e: st(e[e.index < J]) if (e.index < J).sum() > 60 else (np.nan,) * 3
    print(f"{'hold QQQ (price only)':34s}{show(pre(q))}  |  {show(st(q[:bt.sessions[-1]], J))}")
    for fill, nm in ((.5, "mid fills"), (0., "bid/ask fills")):
        (b, lb), (f, lf) = run(none, fill), run(cheap, fill); res[fill] = (st(b, J), st(f, J))
        for n, e in (("wheel", b), ("wheel + call filter", f)): print(f"{n + ', ' + nm:34s}{show(pre(e))}  |  {show(st(e, J))}")
        if fill: x, y = sold(lb), sold(lf); print(f"   calls sold in the judged period: {len(x)} -> {len(y)}; dropped {[(f'{d:%m-%d}', k) for d, k in sorted(x - y)]}; new {[(f'{d:%m-%d}', k) for d, k in sorted(y - x)]}"); diff = len(x - y)
    good = all(f[0] > b[0] and f[1] > b[1] and f[2] >= b[2] - 2 for b, f in res.values())
    print("\nVERDICT:", "INCONCLUSIVE, fewer than 3 calls dropped" if diff < 3 else "PASS" if good else "FAIL")
    print("\nFor information, not part of the verdict")
    for o in range(0, min(100, len(j) - 60), 20):                 # fresh wheel from cash on other start days
        s = j[o:]; print(f"  fresh start {s[0]:%Y-%m-%d}:  wheel {show(st(run(none, .5, s)[0]))}   with filter {show(st(run(cheap, .5, s)[0]))}")
    v, L = cheap.values, len(bt.sessions); rng = np.random.default_rng(0); b, f = (st(run(z, .5, j)[0]) for z in (none, cheap)); w = 0
    for k in rng.integers(20, L - 20, 100):
        z = st(run(pd.Series(np.r_[v[:-L], np.roll(v[-L:], k)], calls.index), .5, j)[0]); w += z[0] >= f[0] and z[1] >= f[1]
    print(f"  100 copies of the filter with scrambled dates: {w} did at least as well on CAGR and Sharpe (fresh start)")


def go(bt, calls, ok, fill, sess):
    keep = bt.sessions
    try:
        bt.sessions = sess or keep
        return wheel(bt, "QQQ", calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ok, fill=fill)
    finally:
        bt.sessions = keep


if __name__ == "__main__":
    main()

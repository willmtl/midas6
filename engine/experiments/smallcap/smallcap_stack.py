"""2026-12-24: the full live stack rebuilt on a small-cap ETF (tickers as arguments, default XBI), at 15:50 NBBO (QUOTE=15:50):
wheel (7d 0.20-delta puts, 0.50-delta calls on down+intra days, roll, exp_same; etf_wheels.py call) + held-shares bull put
spread (0.10/0.02 delta, 7d, only while assigned shares are held; wheel_leads_combo.overlay_a) + 3 weekly double calendars
(0.15 delta, long ~30 DTE, 1% debit each, only when VIX closed > 13 the day before; _stack_iter_helpers.calendar) + monthly
protective put spread (bought 2%/8% OTM, re-struck after a 3% rally, sold at 4x its debit; _stack_iter_helpers.spread).
Every leg sized on the stack's own equity (stack_realism.comp); margin interest (T-bill + 1.5%) on the 5% calendar + spread
debit on share-held days, as stack_iter_check.
shortcuts: held-shares spread at a flat 2 per 100 shares (live caps it at 15% of equity in width); assignment held to the next
open not modelled; calendar at 15:50 here (live trades it at 15:30, smallcap_dcal.py prices that); no earnings block.
Then the QQQ live stack (stack_equity.csv) vs blends, daily rebalanced; IS <= 2023 / OOS 2024+; best days / months share.
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THREADS=1 timeout 3300 python -W ignore engine/experiments/smallcap/smallcap_stack.py XBI"""
import dataclasses
import inspect
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments import wheel as WH
WHEEL = WH.wheel                                                          # the plain wheel: importing batch6 swaps in its patched one
from engine.experiments import wheel_ideas_batch6 as B6
from engine.experiments.wheel import stats
from engine.experiments.wheel_ideas_batch6 import dcal_ret

CAP = 422_594
IS, OOS = slice(None, "2023-12-31"), slice("2024-01-01", None)
fs = lambda x: "{cagr:6.2%} / {sharpe:5.2f} / {max_dd:7.2%}".format(**stats(x))
ST = pd.read_csv(data.ROOT / "stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
vix = pd.read_parquet(sorted((data.ROOT / "fred").glob("VIXCLS_*.parquet"))[-1]).set_index("date")["value"].ffill()
LC = open("engine/experiments/wheel_leads_combo.py").read().splitlines()
HELP = open("engine/experiments/_stack_iter_helpers.py").read().replace("ns['dcal_weeks'](bt, D)", "ns['dcal_weeks'](bt, D, TK)")


def tails(r):
    m = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    tot = np.log1p(r).sum()
    return (f"best 5 days {np.log1p(r.nlargest(5)).sum() / tot:4.0%} of log gain, best 3 months {np.log1p(m.nlargest(3)).sum() / tot:4.0%}; "
            f"worst day {r.min():+.1%}, worst month {m.min():+.1%}; Sharpe without best 5 days "
            f"{r.drop(r.nlargest(5).index).mean() / r.std() * 252 ** .5:.2f}")


for TK in sys.argv[1:] or ["XBI"]:
    bt = Backtest(dataclasses.replace(Config(), universe=(TK, "QQQ")), "2020-03-02")
    sess, t = pd.DatetimeIndex(bt.sessions), bt.t[TK]
    S = t.close.reindex(sess)
    e, log = WHEEL(bt, TK, calls=WH.rules(bt, TK)["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, marks=True)[:2]
    e = e.reindex(sess).ffill().fillna(CAP)
    ns = dict(globals(), bt=bt, sess=sess, t=t, S=S, e=e, TK=TK)
    exec("\n".join(LC[38:91]), ns)                                        # held_of, quote, overlay_a on this ticker
    held = ns["held_of"](log)
    pA = ns["overlay_a"](e, log) - e
    exec(HELP, ns)                                                        # spread, calendar on this ticker
    first = set(pd.Series(sess, sess).groupby(sess.to_period("M")).first())
    F3, last = set(), None
    for d in sess:                                                        # monthly buy + re-strike after a 3% rally (restrike(0.03))
        if d in first or (last is not None and S[d] >= 1.03 * S[last]):
            F3.add(d); last = d
    ON = set(sess[vix.reindex(sess - pd.Timedelta(days=1), method="ffill").values > 13])
    pD = ns["calendar"](0.15, 30, on=ON)
    pS, slog = ns["spread"](0.02, 0.08, 1.0, k=4, fr=F3)
    rate = bt.rate.reindex(sess).ffill().fillna(0) / 252
    comp = lambda p, extra=0.0: e.iloc[0] * (1 + e.pct_change().fillna(0) + p.diff().fillna(0) / e.shift(1).bfill() - extra).cumprod()
    V = {f"{TK} wheel alone": e, f"{TK} wheel + held-shares put spread": comp(pA),
         f"{TK} wheel + 3 double calendars": comp(3 * pD), f"{TK} wheel + protective put spread": comp(pS),
         f"{TK} full stack": comp(pA + 3 * pD + pS, (0.03 + 0.02) * held * (rate + 0.015 / 252)),
         f"3 {TK} double calendars alone (on {CAP:,} flat)": CAP + 3 * pD}
    print(f"\n#### {TK}: shares held {held.mean():.0%} of days, assignments {sum(l[1] == 'assigned' for l in log)}, "
          f"calendar weeks gated on {len(ON)} of {len(sess)} days, protective spreads bought {len(slog)}")
    print(f"{'variant':52s} {'all CAGR/Sharpe/DD':26s} {'IS':26s} {'OOS':26s}")
    for nm, g in V.items():
        print(f"{nm:52s} {fs(g):26s} {fs(g[IS]):26s} {fs(g[OOS]):26s}")
    for nm in (f"{TK} wheel alone", f"{TK} full stack"):
        print(f"  {nm}: {tails(V[nm].pct_change().dropna())}")
    full = V[f"{TK} full stack"]
    r1, r0 = full.pct_change(), ST.pct_change()
    j = r0.index.intersection(r1.index)[1:]
    r1, r0 = r1[j].fillna(0), r0[j].fillna(0)
    print(f"\n-- beside the QQQ live stack: daily corr {r0.corr(r1):+.2f}, weekly corr "
          f"{(1 + r0).resample('W-FRI').prod().corr((1 + r1).resample('W-FRI').prod()):+.2f}")
    for w in (0, 0.1, 0.2, 0.3, 0.5, 1.0):
        m = (1 + (1 - w) * r0 + w * r1).cumprod()
        print(f"   QQQ stack {1 - w:.0%} + {TK} full stack {w:.0%}: all {fs(m)} | IS {fs(m[IS])} | OOS {fs(m[OOS])}")
    for d in sorted(r1.nlargest(5).index):
        print(f"   {TK} full stack best day {d:%Y-%m-%d} {r1[d]:+.2%} (QQQ stack {r0[d]:+.2%}, {TK} {S.pct_change()[d]:+.2%})")

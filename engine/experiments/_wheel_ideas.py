"""Shared bits for the RESEARCH_LOG 2026-12-21 untested-ideas QQQ wheel scripts (wheel_strangle_flat, wheel_jade_ratio,
wheel_rsi_intraday, wheel_pivot_4h): the live-wheel control (put 0.20 / 7 days / +roll / earnings skip, 0.50 calls on
'down+intra', as pivot_r2_calls.py), the full metric set over the four periods, month-tail split vs the control,
extra option legs riding on the wheel's put sales, and QQQ 5-min bars known at 15:45.
START=YYYY-MM-DD shortens the window (smoke tests); no QUOTE in the env = cached 16:15 EOD chains, report marked SMOKE.
Not run on its own."""
import os
import dataclasses
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

START = os.environ.get('START', '2020-03-02')
SMOKE = not os.environ.get('QUOTE')
PERIODS = (('all', None, None), ('IS 2020-23', None, '2023'), ('OOS 2024+', '2023-12-29', None),
           ('slide 21-11..22-12', '2021-11-19', '2022-12-28'))


def setup():
    bt = Backtest(dataclasses.replace(Config(), universe=('QQQ',)), START)
    sess = pd.DatetimeIndex(bt.sessions)
    base = dict(dte=7, exp_same=True, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))
    print(f"loaded QQQ {sess[0]:%Y-%m-%d}..{sess[-1]:%Y-%m-%d} QUOTE={os.environ.get('QUOTE', 'none (SMOKE)')}", flush=True)
    return bt, sess, base, rules(bt, 'QQQ')['down+intra']


def run(bt, sess, base, calls, pd_=0.20, **kw):
    """Live wheel with overrides; equity on every session, the log and the attribution dict."""
    e, log = wheel(bt, 'QQQ', calls, True, pd_, **(dict(cd=0.5) | base | kw))
    return e.reindex(sess).ffill(), log, e.attrs


def metrics(e):
    r = e.pct_change().dropna(); m = e.resample('ME').last().pct_change().dropna()
    yrs = len(r) / 252; cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    dd = e / e.cummax() - 1; ulcer = np.sqrt((dd ** 2).mean())
    q = m.quantile(.05)
    return dict(cagr=100 * cagr, dd=100 * dd.min(), sharpe=r.mean() / r.std() * 252 ** .5,
                omega=r[r > 0].sum() / -r[r < 0].sum(), sortino=r.mean() / r[r < 0].std() * 252 ** .5,
                cvar5m=100 * m[m <= q].mean(), martin=cagr / ulcer if ulcer else np.nan,
                worst_d=100 * r.min(), worst_m=100 * m.min())


def rows(name, e):
    out = []
    for per, a, b in PERIODS:
        s = e[a:b].dropna()
        out.append(f"  {name:30s} {per:20s} " + (" ".join(f"{k} {v:.2f}" for k, v in metrics(s).items()) if len(s) > 30 else "n/a (window too short)"))
    return out


def tails(name, e, e0):
    """No-average rule: monthly return gap vs the control, the 3 best / worst months and the gap without the best 3."""
    g = (e.resample('ME').last().pct_change() - e0.resample('ME').last().pct_change()).dropna() * 100
    if not len(g):
        return [f"  {name}: no months"]
    s = g.sort_values()
    return [f"  {name}: months {len(g)} better {(g > 0).sum()} worse {(g < 0).sum()} sum gap {g.sum():.2f}pp, without best 3 {s.iloc[:-3].sum():.2f}pp; "
            f"best {', '.join(f'{d:%Y-%m} {v:+.2f}' for d, v in s.iloc[::-1][:3].items())}; worst {', '.join(f'{d:%Y-%m} {v:+.2f}' for d, v in s.iloc[:3].items())}"]


def puts_sold(log, att):
    """[(fill day, strike, bid, expiration, contracts)] of every wheel put sale."""
    return [(l[0], l[2], l[3], l[4], att['n'][l[0]]) for l in log if l[1] == 'sold P']


def near(bt, surf, exp, target, by='delta'):
    """Liquid contract of expiration exp nearest |delta| (or strike) target, None if none (pick()'s spread filter)."""
    if surf is None or surf.empty:
        return None
    g = surf[(surf.expiration == exp) & (surf.bid > 0) & (surf.ask - surf.bid <= bt.cfg.costs.max_spread_pct * (surf.ask + surf.bid) / 2 + 0.05)]
    if not len(g):
        return None
    return g.loc[((g.delta.abs() if by == 'delta' else g.strike) - target).abs().idxmin()]


def overlay(bt, sess, e, log, att, add):
    """Extra legs on the wheel's put sales: add(f, k, bid, exp, n) -> [(row, q)], q signed contracts (< 0 short, sold at
    the bid; > 0 long, bought at the ask). Held to expiry, settled at intrinsic on the expiry session's close, marked at
    intrinsic like the wheel's own short. Returns (total equity, per-package P&L Series by fill day).
    shortcut: a new package only once the previous one expired (a +roll resale gets none); overlay cash earns no T-bill
    interest; no margin requirement modelled for naked legs; an ITM short call settles in cash (no short shares)."""
    Sv = bt.t['QQQ'].close.reindex(sess).ffill().to_numpy()
    cash, val, pnl, last = np.zeros(len(sess)), np.zeros(len(sess)), {}, -1
    for f, k, b, x, n in puts_sold(log, att):
        i = sess.get_loc(f)
        if i < last:                                                   # previous package still open
            continue
        for row, q in add(f, k, b, x, n) or []:
            j = min(max(np.searchsorted(sess, row.expiration, side='right') - 1, i + 1), len(sess) - 1)
            intr = np.maximum(row.strike - Sv, 0) if row.right == 'P' else np.maximum(Sv - row.strike, 0)
            px = row.bid if q < 0 else row.ask
            cash[i] -= q * px * 100; cash[j] += q * intr[j] * 100
            val[i:j] += q * intr[i:j] * 100                            # marked at intrinsic until the expiry close settles it
            pnl[f] = pnl.get(f, 0) + q * (intr[j] - px) * 100; last = max(last, j)
    return e + pd.Series(cash.cumsum() + val, sess), pd.Series(pnl, dtype=float)


def pnl_lines(name, pnl):
    """Per-package overlay P&L: count, quantiles, best / worst 3 and the total without the best 3; by year."""
    if not len(pnl):
        return [f"  {name}: no packages"]
    s = pnl.sort_values(); y = pnl.groupby(pnl.index.year).sum().round(0).astype(int).to_dict()
    return [f"  {name}: n {len(s)} win {(s > 0).mean():.0%} q10/50/90 {s.quantile([.1, .5, .9]).round(0).tolist()} total {s.sum():.0f} "
            f"w/o best 3 {s.iloc[:-3].sum():.0f}; worst {', '.join(f'{d:%Y-%m-%d} {v:.0f}' for d, v in s.iloc[:3].items())}; by year {y}"]


def write(name, out):
    p = f"engine/reports/{name}{'_SMOKE' if SMOKE else ''}.md"
    head = "SMOKE RUN (cached 16:15 EOD chains, short window): NOT RESULTS\n" if SMOKE else ""
    _tmp = str(p) + ".tmp"
    open(_tmp, 'w').write(head + "```\n" + "\n".join(out) + "\n```\n")
    os.replace(_tmp, p)
    print("wrote", p, flush=True)


def bars_1545(sess):
    """QQQ regular-session 5-min bars (raw) per session, index = bar start (America/New_York).
    shortcut: a day whose 5-min fetch fails is left out (the RSI then skips it)."""
    out = {}
    for d in sess:
        try:
            b = data.bars_5m('QQQ', f"{d:%Y-%m-%d}")
        except Exception as x:
            print(f"  5m {d:%Y-%m-%d}: {str(x)[:60]}", flush=True); continue
        if len(b):
            out[d] = b
    print(f"5-min bars: {len(out)}/{len(sess)} sessions", flush=True)
    return out


def binned(b, minutes, cut=None):
    """Bars of `minutes` anchored at 09:30 from 5-min bars (OHLC); cut='15:45' keeps only 5-min bars starting before it."""
    if cut:
        b = b[b.index.strftime('%H:%M') < cut]
    k = ((b.index.hour * 60 + b.index.minute - 570) // minutes).to_numpy()
    return b.groupby(k).agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'})

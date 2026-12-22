"""Reddit's favourite: 0DTE credit spreads / iron condors (r/thetagang, r/options). Same-day expiry on SPY (daily expiries
from 2022-11-14, Mon/Wed/Fri before), 5-minute NBBO (intraday.frame). Entry at 10:00 / 12:00 / 15:00: short the OTM
strike nearest |delta| 0.10 (or 0.05 / 0.20), long the strike $1 further out (~ a 10-wide SPX spread). Put credit spread,
call credit spread, iron condor. Management: hold to the close (settled at intrinsic on the daily close), take profit at
25% / 50% of credit, stop at debit = 2x credit, both. Sell at bid / buy at ask; 'mid' = hold at mid as the cost-free
reference. Return = P&L / (width - credit) per trade, the risk capital. Columns all | IS <= 2023 | OOS 2024+.
--tk SPXW / XSP: cash-settled index 0DTE, settled at SPX = 15:55 parity spot x SPY close / SPY 15:55 (Polygon has no
index bars). --w = spread width in points, --fee = $ per contract per leg (IBKR all-in), charged at entry and on early
exits; index legs held to the close settle in cash with no exit fee.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/zerodte.py [--every 1] [--tk SPXW --w 10 --fee 1.25]"""
import os
import argparse
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.intraday import frame

ap = argparse.ArgumentParser(); ap.add_argument('--every', type=int, default=1); ap.add_argument('--tk', default='SPY')
ap.add_argument('--w', type=float, default=1.0); ap.add_argument('--fee', type=float, default=0.0)
ap.add_argument('--iv', default='5m'); ap.add_argument('--mid', action='store_true')  # mid: entry at mid, exits at bid/ask
args = ap.parse_args()
TK, W, FEE = args.tk, args.w, args.fee / 100
close = data.bars('SPY' if TK in ('SPXW', 'XSP') else TK)['close']
if TK in ('SPXW', 'XSP'):
    from engine.experiments.orb import bars5
    spy = bars5('SPY')
    spy1555 = spy.open[spy.index.strftime('%H:%M') == '15:55']
    spy1555.index = pd.DatetimeIndex(spy1555.index.date)
days = [d for d in close.index[close.index >= '2021-01-01'] if d >= pd.Timestamp('2022-11-14') or d.weekday() in (0, 2, 4)]


def leg(x, right, target):
    """(short row, long row) for one side at one mark, or None."""
    b, a, sgn = ('Pb', 'Pa', -1) if right == 'P' else ('Cb', 'Ca', 1)
    x = x[(x.strike - x.S) * sgn > 0]
    if x.empty:
        return None
    iv = vol.implied_vol((x[b] + x[a]) / 2, x.S, x.strike, x['T'], right, x.r)
    d = np.abs(vol.bs_delta(x.S, x.strike, x['T'], iv, right, x.r))
    ok = ~np.isnan(d)
    if not ok.any():
        return None
    s = x[ok].iloc[int(np.argmin(np.abs(d[ok] - target)))]
    lo = x[x.strike == s.strike + sgn * W]
    return (s, lo.iloc[0]) if len(lo) else None


def trade(g, C, te, sides, target):
    """Per-variant returns for one session/entry, or {}."""
    x = g[g.t == te]
    legs = [(r, leg(x, r, target)) for r in sides]
    if not x.size or any(l is None for _, l in legs):
        return {}
    col = {'P': ('Pb', 'Pa'), 'C': ('Cb', 'Ca')}
    m = lambda o, r: (o[col[r][0]] + o[col[r][1]]) / 2
    credit = sum((m(s, r) - m(l, r)) if args.mid else s[col[r][0]] - l[col[r][1]] for r, (s, l) in legs) - 2 * len(legs) * FEE
    mid = sum((s[col[r][0]] + s[col[r][1]] - l[col[r][0]] - l[col[r][1]]) / 2 for r, (s, l) in legs)
    pay = sum(max((s.strike - C) if r == 'P' else (C - s.strike), 0) - max((l.strike - C) if r == 'P' else (C - l.strike), 0)
              for r, (s, l) in legs)
    risk = W - credit
    if credit <= 0.01 or risk <= 0:
        return {}
    out = {'hold': (credit - pay) / risk, 'mid': (mid - pay) / (W - mid)}
    later = g[g.t > te].set_index(['t', 'strike'])
    path = []   # per-mark buy-back debit of each side
    for t in sorted(set(g.t[g.t > te])):
        try:
            path.append([later.loc[(t, s.strike), col[r][1]] - later.loc[(t, l.strike), col[r][0]] for r, (s, l) in legs])
        except KeyError:
            continue
    for name, tp, sl in (('tp50', .5, None), ('tp25', .25, None), ('sl2x', None, 2), ('tp50+sl2x', .5, 2)):
        pnl = credit - pay
        for debit in map(sum, path):
            if (tp and debit <= (1 - tp) * credit) or (sl and debit >= sl * credit):
                pnl = credit - debit - 2 * len(legs) * FEE; break
        out[name] = pnl / risk
    if len(legs) == 2:   # r/options "breakeven IC": each side stopped alone once its debit reaches the whole IC credit
        pnl = credit
        for i, (r, (s, l)) in enumerate(legs):
            hit = next((p[i] for p in path if p[i] >= credit), None)
            pnl -= hit + 2 * FEE if hit is not None else \
                max((s.strike - C) if r == 'P' else (C - s.strike), 0) - max((l.strike - C) if r == 'P' else (C - l.strike), 0)
        out['beIC'] = pnl / risk
    return out


def scalp(g, right):
    """r/options 1n8dxub: buy the ~0.50-delta 0DTE option at 10:00 ask, sell at bid on +20% / -50% or after 30 min."""
    x = g[g.t == '10:00']
    if x.empty:
        return None
    b, a = ('Pb', 'Pa') if right == 'P' else ('Cb', 'Ca')
    k = x.strike.iloc[int(np.argmin(np.abs(x.strike - x.S)))]
    entry = x[x.strike == k][a].iloc[0]
    if not entry > 0:
        return None
    later = g[(g.strike == k) & (g.t > '10:00') & (g.t <= '10:30')].sort_values('t')
    for bid in later[b]:
        if bid >= 1.2 * entry or bid <= .5 * entry:
            return bid / entry - 1
    return later[b].iloc[-1] / entry - 1 if len(later) else None


rows = []
for d in days[::args.every]:
    try:
        g = frame(TK, d, d, args.iv)
    except Exception as e:
        print(d.date(), 'skip', e); continue
    if g is None or d not in close.index:
        continue
    C = close[d]
    if TK in ('SPXW', 'XSP'):
        s55 = g[g.t == '15:55'].S
        if s55.empty or d not in spy1555.index:
            continue
        C = s55.iloc[0] * close[d] / spy1555[d]
    for te in ('10:00', '12:00', '15:00'):
        for struct, sides in (('put', 'P'), ('call', 'C'), ('condor', 'PC')):
            for target in (.05, .10, .20):
                for k, v in trade(g, C, te, sides, target).items():
                    rows.append(dict(d=d, te=te, struct=struct, delta=target, mgmt=k, r=v))
    for right in 'PC':
        v = scalp(g, right)
        if v is not None:
            rows.append(dict(d=d, te='10:00', struct=f'long{right}', delta=.5, mgmt='scalp', r=v))
df = pd.DataFrame(rows)
_dst = f'/app/engine/.cache/zerodte_{TK}_w{W:g}_f{args.fee:g}_{args.iv}' + ('_mid' if args.mid else '') + '.parquet'
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)


def stats(x):
    n_yr = len(x) / max((x.d.max() - x.d.min()).days / 365.25, .1)
    r = x.r
    return (f"{len(r):5d} {r.mean() * 100:+6.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+5.1f} "
            f"win {(r > 0).mean() * 100:3.0f}% worst {r.min() * 100:+5.0f}% ShpY {r.mean() / r.std() * np.sqrt(n_yr):+5.2f}")


print(f"{TK} 0DTE, return per trade on risk capital (width - credit). n mean t win worst annualised-Sharpe")
for (te, s, dl, m), x in df.groupby(['te', 'struct', 'delta', 'mgmt']):
    print(f"{te} {s:6s} d{dl:.2f} {m:10s} | {stats(x)} | {stats(x[x.d.dt.year <= 2023])} | {stats(x[x.d.dt.year >= 2024])}")

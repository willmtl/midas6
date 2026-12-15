"""When in the day to buy back the short put on a final-wheel roll. Every roll (put closed in profit after a drop,
bought back and replaced the next session) on 5-minute NBBO (ThetaData chain_5m): the closed put's ask and the new
put's bid at each mark vs 15:55 (~ the close the backtest uses). Same two contracts at every mark, so the payoff is
identical and the net credit gap is the whole timing effect. Also: the closed put's mid IV through the day, and an
"IV dip" rule (roll at the first mark from 10:00 where that IV is k% under its 09:45 value, else 15:55).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_buyback_tod.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
skip = pd.Series(earnings_block(bt.sessions), sess)
eq, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
sold = [e for e in log if e[1] == 'sold P']


def leg(f, k, exp, side):
    q = data.chain_5m('QQQ', f.date(), pd.Timestamp(exp).date())
    q = q[(q.right == 'P') & np.isclose(q.strike, k) & (q.bid > 0) & (q.ask >= q.bid)]
    return q.assign(slot=q.timestamp.dt.strftime('%H:%M')).drop_duplicates('slot').set_index('slot')[side if side else ['bid', 'ask', 'timestamp']]


C = bt.t['QQQ'].close


def repick(f, exp, px, old_ask):
    """Per mark: put nearest 0.20 delta at that mark's spot in the new expiry, sold at its bid and held to expiry
    (paid at intrinsic on the expiry close), minus the old put's ask then. $/share; ignores what happens after."""
    q = data.chain_5m('QQQ', f.date(), pd.Timestamp(exp).date())
    q = q[(q.right == 'P') & (q.bid > 0) & (q.ask >= q.bid)].assign(slot=lambda z: z.timestamp.dt.strftime('%H:%M'))
    q = q[q.slot.isin(RP) & q.slot.isin(px.index)]
    S = px.reindex(q.slot).to_numpy()
    T = ((pd.Timestamp(exp).tz_localize('America/New_York') + pd.Timedelta(hours=16) - q.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
    r = bt.rate.get(f, 0)
    q = q.assign(ad=np.abs(vol.bs_delta(S, q.strike, T, vol.implied_vol((q.bid + q.ask) / 2, S, q.strike, T, 'P', r), 'P', r))).dropna(subset=['ad'])
    sx = C.asof(pd.Timestamp(exp))
    best = q.loc[(q.ad - 0.20).abs().groupby(q.slot).idxmin()].set_index('slot')
    return best.bid - np.maximum(best.strike - sx, 0) - old_ask.reindex(best.index)


DTES = (7, 14, 21, 30)


def exps(f, e7):
    """Expiry nearest each DTE on session f (7 = the backtest's own), settled inside the data."""
    ex = pd.DatetimeIndex(sorted(set(bt.t['QQQ'].surface(f, 'P', bt.rate[f]).expiration)))
    out = {d_: ex[np.abs((ex - f).days - d_).argmin()] for d_ in DTES[1:]} | {7: pd.Timestamp(e7)}
    return {d_: x for d_, x in out.items() if x <= C.index[-1]}


RP = ['09:45', '10:00', '10:30', '11:00', '12:00', '13:00', '14:00', '15:00', '15:30', '15:45', '15:55']
rows = []
for d, what in [e[:2] for e in log]:
    if what != 'rolled':
        continue
    f = sess[sess.get_loc(d) + 1]
    old = [s for s in sold if s[0] <= d][-1]; new = next((s for s in sold if s[0] == f), None)
    if new is None:
        continue
    try:
        o, nw, b = leg(f, old[2], old[4], None), leg(f, new[2], new[4], 'bid'), data.bars_5m('QQQ', f.date())
    except Exception as ex:
        print('skip', f.date(), ex); continue
    if o.empty or nw.empty or b.empty or '15:55' not in o.index or '15:55' not in nw.index:
        continue
    px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
    S = px.reindex(o.index).to_numpy()
    T = (pd.Timestamp(old[4]).tz_localize('America/New_York') + pd.Timedelta(hours=16) - o.timestamp).dt.total_seconds() / vol.YEAR_SECONDS
    iv = pd.Series(vol.implied_vol((o.bid + o.ask) / 2, S, old[2], T.to_numpy(), 'P', bt.rate.get(f, 0)), o.index)
    rows.append(dict(day=f, ask=o.ask, net=nw - o.ask, iv=iv, prem=old[3], n=eq[f] // (new[2] * 100), rp={dt_: repick(f, x, px, o.ask) for dt_, x in exps(f, new[4]).items()}))
print(f'{len(rows)} rolls with 5-min quotes (of {sum(e[1] == "rolled" for e in log)})')

YRS = (sess[-1] - sess[0]).days / 365.25
SL = ['09:35', '09:45', '10:00', '10:30', '11:00', '12:00', '13:00', '14:00', '15:00', '15:30', '15:45', '15:55']
print('\nmark   old ask vs 15:55 (median / mean, cheaper %)   net roll credit vs 15:55 $/sh (mean, better %)   old IV / 15:55 IV (median)')
for s in SL:
    a = np.array([r['ask'].get(s, np.nan) / r['ask']['15:55'] - 1 for r in rows])
    g = np.array([r['net'].get(s, np.nan) - r['net']['15:55'] for r in rows])
    usd = np.nansum([(r['net'].get(s, np.nan) - r['net']['15:55']) * 100 * r['n'] for r in rows])
    v = np.array([r['iv'].get(s, np.nan) / r['iv'].get('15:55', np.nan) for r in rows])
    a, g, v = a[np.isfinite(a)], g[np.isfinite(g)], v[np.isfinite(v)]
    print(f'{s}  {np.median(a) * 100:+6.1f}% / {a.mean() * 100:+6.1f}%  {(a < 0).mean() * 100:4.0f}%'
          f'          {g.mean():+.3f}  {(g > 0).mean() * 100:4.0f}%  (n {len(g)}, t {g.mean() / g.std(ddof=1) * len(g) ** .5:+.1f}, {usd / YRS / eq.mean() * 1e4:+.0f} bp/yr)   {np.median(v):.3f}')

print('\nIV-dip rule: roll at the first mark >= 10:00 where the old put IV <= (1-k) x its 09:45 IV, else 15:55')
for k in (0.05, 0.10, 0.15, 0.20):
    g, hit = [], 0
    for r in rows:
        iv0, s = r['iv'].get('09:45', np.nan), None
        if np.isfinite(iv0):
            s = next((x for x in r['iv'].index if x >= '10:00' and r['iv'][x] <= (1 - k) * iv0 and x in r['net'].index), None)
        hit += s is not None
        g.append(r['net'][s] - r['net']['15:55'] if s else 0.0)
    g = np.array(g)
    print(f'  k {k:.0%}: triggered {hit}/{len(rows)}, net credit vs 15:55 mean {g.mean():+.3f} $/sh, '
          f'on triggers {g[g != 0].mean() if (g != 0).any() else 0:+.3f}, better {(g > 0).sum()} worse {(g < 0).sum()}')

for dt_ in DTES:
    print(f'\nRe-picked new put, ~{dt_} DTE (nearest 0.20 delta at the mark, held to expiry) minus old ask, vs the same at 15:55, $/sh')
    for m in RP:
        d_ = [r['rp'][dt_].get(m, np.nan) - r['rp'][dt_].get('15:55', np.nan) if dt_ in r['rp'] else np.nan for r in rows]
        g = np.array(d_); ok = np.isfinite(g)
        usd = np.nansum(g * 100 * np.array([r['n'] for r in rows]))
        g = g[ok]
        print(f'  {m}  mean {g.mean():+.3f}  median {np.median(g):+.3f}  better {(g > 0).mean() * 100:3.0f}%  t {g.mean() / g.std(ddof=1) * len(g) ** .5:+.1f}  {usd / YRS / eq.mean() * 1e4:+.0f} bp/yr  (n {len(g)})')

"""The three open leads on the final QQQ wheel, alone and stacked:
  A  bull put spread 0.10/0.02 delta, 7d, x2 per 100 shares on every day the wheel holds shares (wheel_gated_put_check.path: daily marks,
     $0.65/contract/leg, 25% of the spread slip);
     A3 = 3 spreads when QQQ closed down > 1% that day, else 2
  B  monthly 30d put 2% OTM x0.5 of equity/QQQ, half sold at the bid once it reaches 3x cost (wheel_ten.py hedge)
  C  net liquidity (WALCL - TGA - RRP) 4-week change > 0: puts at 1.5x, else 1.0x (wheel_lever_apply.py);
     Cs = Sharpe-tie version on 1.0x / off 0.7x
Stacking: C changes the wheel itself, A and B are overlays sized on that wheel's equity and held lots.
Edge = CAGR minus the plain wheel at the constant leverage giving the same max DD (0.5..2.0). IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -m engine.experiments.wheel_leads_combo"""
import dataclasses
import itertools
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess, t = pd.DatetimeIndex(bt.sessions), bt.t['QQQ']
S = t.close.reindex(sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
            puts=~pd.Series(earnings_block(bt.sessions), sess))
run = lambda **k: (lambda r: (r[0].reindex(sess).ffill().fillna(CAP), r[1]))(wheel(bt, 'QQQ', **(base | k)))
LEV = {L: stats(run(lev=L)[0]) for L in np.arange(0.5, 2.01, 0.1).round(1)}
dd, cg = np.array([-v['max_dd'] for v in LEV.values()]), np.array([v['cagr'] for v in LEV.values()])
o = np.argsort(dd)
edge = lambda s: (s['cagr'] - np.interp(-s['max_dd'], dd[o], cg[o])) * 100

f0 = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
rrp = f0('RRPONTSYD').reindex(f0('WALCL').index, method='ffill').fillna(0) * 1000
liq = np.log((f0('WALCL') - f0('WTREGEN') - rrp).dropna())
liq.index = liq.index + pd.Timedelta(days=2)                 # Wednesday level known Friday
liq_up = (liq.diff(4) > 0).reindex(sess, method='ffill').fillna(False)


def held_of(log):
    h = pd.Series(False, sess)
    for l in log:
        if l[1] == 'assigned':
            h[l[0]:] = True
        elif l[1] == 'called away':
            h[l[0]:] = False                                      # shares leave at d's close, where overlays open
    return h


def quote(d, k, x, f):
    s = t.surface(d, 'P', bt.rate.get(d, 0))
    q = s[(s.strike == k) & (s.expiration == x)] if s is not None else []
    if len(q):
        return f(q.iloc[0])
    r = t.quote(d, 'P', k, x)   # the surface drops expiry-day (T=0) rows: use the raw chain
    return f(pd.Series({'bid': r[0], 'ask': r[1]})) if r else np.nan


def overlay_a(e, log, k3=False, fee=0.65, slip=0.25):
    """Back-to-back bull put spreads on held days, marked daily at mid, ITM legs closed at expiry at ask/bid (intrinsic
    if unquoted), fee per contract per leg, slip = share of the spread; realized losses carried at rate + 1.5% until the
    next cash day (wheel_gated_put_check.path, no roll)."""
    held = held_of(log)
    ret, busy = e.pct_change().fillna(0), None
    ask = lambda q: q.ask + slip * (q.ask - q.bid); bid = lambda q: q.bid - slip * (q.ask - q.bid)
    legs = ((0.10, -1), (0.02, 1))
    for d in sess[held.values]:
        if busy is not None and d <= busy:
            continue
        o = [pick(t.surface(d, 'P', bt.rate.get(d, 0)), de, 7, (max(de - 0.05, 0.01), de + 0.05), bt.cfg.costs) for de, _ in legs]
        if any(x is None for x in o) or o[0].expiration != o[1].expiration or pd.Timestamp(o[0].expiration) > sess[-1]:
            continue
        xs = busy = sess[sess.searchsorted(pd.Timestamp(o[0].expiration))]
        size, prev = (3 if k3 and o[0].spot / S.shift()[d] < 0.99 else 2) * e[d] / S[d], d
        last = [ask(x) if n > 0 else bid(x) for (_, n), x in zip(legs, o)]
        ret[d] -= size * 2 * fee / 100 / e[d]
        v0 = pv = sum(n * m for (_, n), m in zip(legs, last))
        for day in sess[(sess > d) & (sess <= xs)]:
            for j, ((_, n), x) in enumerate(zip(legs, o)):
                intr = max(x.strike - S[day], 0)
                m = quote(day, x.strike, x.expiration, lambda q: (q.bid + q.ask) / 2) if day < xs else \
                    (np.nan_to_num(quote(day, x.strike, x.expiration, ask if n < 0 else bid), nan=intr) if intr > 0 else intr)
                last[j] = m if np.isfinite(m) else max(last[j], intr)
            v = sum(n * m for (_, n), m in zip(legs, last))
            ret[day] += size * (v - pv) / e[prev]
            pv, prev = v, day
        ret[xs] -= size * sum(S[xs] < x.strike for x in o) * fee / 100 / e[xs]
        loss = -size * (pv - v0)
        if loss > 0:
            nxt = sess[(sess > xs) & ~held.values]
            ret[xs] -= loss * (bt.rate.get(xs, 0) + 0.015) * ((nxt[0] if len(nxt) else sess[-1]) - xs).days / 365 / e[xs]
    return e.iloc[0] * (1 + ret).cumprod()


first = set(pd.Series(sess, sess).groupby(sess.to_period('M')).first())


def overlay_b(e, otm=0.02, dte=30, ratio=0.5, k=3, frac=0.5):
    """Dollar P&L path of the monthly crash put, sized on e at each purchase."""
    pnl, pos, prev = pd.Series(0.0, sess), None, 0.0
    for d in sess:
        s = t.surface(d, 'P', bt.rate.get(d, 0))
        mark = 0.0
        if pos is not None:
            if d >= pos['exp']:
                pnl[d] += max(pos['k'] - S[d], 0) * 100 * pos['n'] - prev; pos = None; prev = 0.0
            else:
                m = s[(s.strike == pos['k']) & (s.expiration == pos['exp'])] if s is not None else []
                bid = m.iloc[0].bid if len(m) else None
                mark = bid * 100 * pos['n'] if bid is not None else prev
                if d in first:
                    pnl[d] += mark - prev; pos = None; prev = mark = 0.0
                elif bid is not None and not pos['took'] and bid >= k * pos['cost']:
                    pos['n'] -= max(1, round(frac * pos['n'])); pos['took'] = True
                    pnl[d] += mark - prev; prev = mark = bid * 100 * pos['n']
                    if not pos['n']:
                        pos = None
        if d in first and pos is None and s is not None:
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]
            n = max(1, round(ratio * e[d] / (100 * S[d])))
            pos = dict(k=c.strike, exp=c.expiration, n=n, cost=c.ask, took=False); pnl[d] -= c.ask * 100 * n
            mark = c.bid * 100 * n
        if pos is not None:
            pnl[d] += mark - prev; prev = mark
    return pnl.cumsum()


if __name__ == "__main__":
    fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
    print("[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | edge vs constant leverage at the same max DD")
    wheels = {'': run(), 'C': run(lev=pd.Series(1.0, sess).where(~liq_up, 1.5)),
              'Cs': run(lev=pd.Series(0.7, sess).where(~liq_up, 1.0))}
    for c, (e, log) in wheels.items():
        for a, b in itertools.product(('', 'A', 'A3'), (False, True)):
            g = overlay_a(e, log, a == 'A3') if a else e
            if b:
                g = g + overlay_b(e)
            name = '+'.join(x for x in (a, 'B' if b else '', c) if x) or 'final wheel'
            s = stats(g)
            print(f"  {name:10s} {fs(s)} | {fs(stats(g[IS]))} | {fs(stats(g[OOS]))} | edge {edge(s):+6.2f}", flush=True)

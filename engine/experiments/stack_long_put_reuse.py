# One longer-dated QQQ put reused across several wheel cycles, in place of the live stack's monthly H put spread
# (2%/8% OTM, 1x notional, take 4x). Full stack basket (wheel + A + D + 4%-day swing sleeve, ttt_stack_legs.parquet)
# with H swapped: tot - H + alt / equity. Every hedge is bought at the ask, marked daily at the executable bid (spread:
# long bid - short ask) and sold at the bid; expiry pays intrinsic; $0.65 a contract a leg. Equal premium budget: the
# alternative's contracts are scaled so the premium it pays over 2020-03..2026 equals H's (linear scaling, rounding ignored).
# The long puts use ThetaData EOD put quotes up to 800 DTE (leaps_dip.chain_day / marks; the stack's 15:50 chains stop at
# 60 DTE), so they are marked at the close bid, H at 15:50. Fetch is serial (one ThetaData session).
# Variants: put otm below spot, ~dte days, sold and re-bought when <= left days remain or at k x the entry price.
# Output: engine/reports/stack_long_put_reuse.txt
import dataclasses, pickle, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine import data
_src = open('engine/experiments/leaps_dip.py').read()   # its module import needs top10_pit.json: take only the fetch helpers
exec(_src[_src.index('def _puts'):_src.index('def trades')], globals())

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, S = bt.t['QQQ'], bt.t['QQQ'].close
ns = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache, written by stack_orders_dump.py
sess, e, HL = ns['sess'], ns['e'], ns['HL']
e0 = e.shift(1).bfill().reindex(sess)
legs = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet').reindex(sess).fillna(0)
FEE = 0.65

def h_exec():
    """H re-marked at executable prices: entry ask(long) - bid(short), daily bid(long) - ask(short), floored at 0."""
    pnl, prem = pd.Series(0.0, sess), 0.0
    for _, h in HL.iterrows():
        q1, q2 = t.quote(h.d, 'P', h.k1, h.X), t.quote(h.d, 'P', h.k2, h.X)
        deb = (q1[1] - q2[0]) if q1 and q2 else h.deb
        prem += deb * 100 * h.n
        prev = max(q1[0] - q2[1], 0) * 100 * h.n if q1 and q2 else deb * 100 * h.n   # held value at entry: exec bid mark
        pnl[h.d] += prev - deb * 100 * h.n - 2 * FEE * h.n
        for d in sess[(sess > h.d) & (sess <= h.end)]:
            if d >= h.X: v = max(h.k1 - S[d], 0) - max(h.k2 - S[d], 0)
            else:
                a, b = t.quote(d, 'P', h.k1, h.X), t.quote(d, 'P', h.k2, h.X)
                v = max(a[0] - b[1], 0) if a and b and a[1] > 0 and b[1] > 0 else prev / 100 / h.n
            pnl[d] += v * 100 * h.n - prev; prev = v * 100 * h.n
        if h.end < h.X: pnl[h.end] -= 2 * FEE * h.n
    return pnl, prem

def long_put(otm, dte, left, k=None):
    """Contracts = 1 x equity / (100 S) at each buy. Returns daily $ P&L, premium paid, log."""
    pnl, pos, prev, prem, LOG = pd.Series(0.0, sess), None, 0.0, 0.0, []
    for d in sess:
        if pos is not None:
            if d >= pos['x']:
                pnl[d] += max(pos['k'] - S[d], 0) * 100 * pos['n'] - prev; LOG[-1][1] = d; pos, prev = None, 0.0
            else:
                b = pos['bid'].get(d)
                m = b * 100 * pos['n'] if b is not None else prev
                pnl[d] += m - prev; prev = m
                if (pos['x'] - d).days <= left or (k and b is not None and b >= k * pos['p']):
                    pnl[d] -= FEE * pos['n']; LOG[-1][1] = d; pos, prev = None, 0.0
        if pos is None:
            s = chain_day('QQQ', d)
            if s is None or not len(s): continue
            s = s.assign(dte=(s.expiration - d).dt.days); s = s[(s.ask > 0) & (s.bid > 0) & (s.dte > left + 5)]
            if not len(s): continue
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]
            n = max(1, round(e0[d] / (100 * S[d])))
            pos = dict(k=c.strike, x=c.expiration, n=n, p=c.ask, bid=marks('QQQ', c.expiration, c.strike, d, c.expiration, {}, col='bid')); prem += c.ask * 100 * n
            pnl[d] -= FEE * n; prev = c.bid * 100 * n; pnl[d] += prev - c.ask * 100 * n
            LOG.append([d, None, c.strike, c.expiration, n, c.ask, c.dte])
    return pnl, prem, LOG

def st(r):
    f = lambda r: "%6.2f / %.2f / %6.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5,
                                            ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
def dd(r, a, b):
    c = (1 + r).cumprod(); return (c[a:b] / c[:b].cummax()[a:b] - 1).min() * 100
WIN = (('2020-03-02', '2020-04-30'), ('2022-01-01', '2022-12-31'), ('2025-02-15', '2025-05-15'))

base = legs.tot - legs.H
hx, hprem = h_exec()
rows = {'no hedge': base, 'current H (mid marks)': legs.tot, 'H exec marks': base + hx / e0}
hp = {'H exec marks': hx}
out = [f"H spreads {len(HL)}, premium paid (exec) ${hprem:,.0f}; H mid-mark sum ${(legs.H * e0).sum():,.0f}, exec sum ${hx.sum():,.0f}"]
for otm, dte, left, k in ((.10, 90, 30, None), (.10, 90, 30, 4), (.05, 90, 30, 4), (.10, 120, 45, 4), (.10, 180, 60, 4), (.15, 180, 60, 4)):
    p, prem, LOG = long_put(otm, dte, left, k)
    sc = hprem / prem; p = p * sc
    nm = f"put {otm:.0%} OTM {dte}d out@{left}d" + (f" take {k}x" if k else "")
    rows[nm] = base + p / e0; hp[nm] = p
    L = pd.DataFrame(LOG, columns=['d', 'end', 'k', 'x', 'n', 'ask', 'dte'])
    out.append(f"{nm}: buys {len(L)}, avg dte at buy {L.dte.mean():.0f}, avg hold {np.mean([(sess.get_loc(b) - sess.get_loc(a)) for a, b in zip(L.d, L.end) if pd.notna(b)]):.0f} sessions, "
               f"premium unscaled ${prem:,.0f} -> scale {sc:.2f} x 1x notional")
out.append(f"\n{'variant':36s} CAGR / Sharpe / maxDD   full | IS 2020-23 | OOS 2024+          DD 2020-03/04, 2022, 2025-03/04")
for nm, r in rows.items():
    out.append(f"{nm:36s} {st(r)}   {', '.join('%.2f' % dd(r, a, b) for a, b in WIN)}")
out.append("\nhedge $ P&L, weekly: sum | IS | OOS | top-3 weeks | sum ex top-3 | worst-5 stack weeks (no hedge) hedge pays there")
W0 = (base * e0).resample('W').sum(); worst = W0.nsmallest(5).index
for nm, p in hp.items():
    w = p.resample('W').sum(); top = w.nlargest(3)
    out.append(f"{nm:36s} {w.sum():+10,.0f} | {w[:'2023'].sum():+10,.0f} | {w['2024':].sum():+10,.0f} | {top.sum():+10,.0f} "
               f"({', '.join(str(x.date()) for x in top.index)}) | {w.sum() - top.sum():+10,.0f} | {w[worst].sum():+10,.0f}")
out.append(f"worst-5 no-hedge weeks: {', '.join(f'{d.date()} {v:+,.0f}' for d, v in W0[worst].items())}")
print('\n'.join(out)); open('engine/reports/stack_long_put_reuse.txt', 'w').write('\n'.join(out) + '\n')

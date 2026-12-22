"""Five QQQ-chain checks on the final wheel (0.20-delta 7-day puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, $208,627, sell at the bid / buy at the ask). IS <= 2023, OOS 2024+.
  cap    live put notional cap: fixed $210,000 vs reviewed each quarter against equity (wheel(ncap=))
  hit    strike from the empirical 5-session move quantile (past 3 years; raw or scaled by 20d RV) instead of 0.20 delta
  swap   put entry replaced by a bull put spread + ATM/+4% call spread, same expiry, held to expiry (no assignment)
  hedge  monthly 5% OTM 30d put overlay x0.5 (wheel_tail_hedge.py) with half (or all) sold once its bid reaches k x cost; GRID=1 for neighbouring k / frac / OTM, SEL=1 for monthly buy gates, OTM=1 for an OTM sweep, SIZE=1 size/take grid, FILL=1 fill haircuts, WF=1 walk-forward, PAGE=1 chart JSON for the qqq_wheel.html tab
  d50    debit put spread (long at the short put's strike, short w lower) bought when the open short put reaches 0.50
         delta, closed when it falls under 0.30 or the put leaves; fills at the next close, overlay P&L
  tom    no new call in the last 3 / first 3 sessions of each month
Edge = CAGR minus the plain wheel's CAGR at the constant leverage giving the same max DD (0.5..1.5 grid).
Run: python engine/experiments/wheel_ten.py [cap hit swap hedge d50 tom]"""
import dataclasses
import json
import os
import sys
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
t, S = bt.t['QQQ'], bt.t['QQQ'].close
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
blk = pd.Series(earnings_block(bt.sessions), sess)
calls = rules(bt, 'QQQ')['down+intra']
base = dict(calls=calls, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk)
run = lambda **k: (lambda r: (r[0].reindex(sess).ffill().fillna(CAP), r[1]))(wheel(bt, 'QQQ', **(base | k)))
e0, log0 = run()
LEV = {L: stats(run(lev=L)[0]) for L in np.arange(0.5, 1.51, 0.1).round(1)}
f = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"


def yret(v, y):   # calendar-year return from the prior year-end close (first session included)
    p = v[:str(y - 1)]
    return v[:str(y)].iloc[-1] / (p.iloc[-1] if len(p) else v[str(y)].iloc[0]) - 1


def edge(s):
    dd, cg = np.array([v['max_dd'] for v in LEV.values()]), np.array([v['cagr'] for v in LEV.values()])
    o = np.argsort(-dd)                                     # interp needs increasing x: -max_dd
    return (s['cagr'] - np.interp(-s['max_dd'], -dd[o], cg[o])) * 100


def show(name, e):
    s = stats(e)
    print(f"  {name:38s} {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOS]))} | edge {edge(s):+6.2f} | end ${e.iloc[-1]:,.0f}")


def head(title):
    print(f"\n## {title}\n  [all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd")
    show('final wheel', e0)


def puts_of(log):
    """(sale day, strike, expiration session, finished ITM) per put sold, held to expiry whatever the wheel did."""
    out = []
    for l in log:
        if l[1] == 'sold P' and pd.Timestamp(l[4]) <= sess[-1]:   # expiry past the data end: outcome unknown
            k = np.searchsorted(sess, l[4], side='right') - 1
            out.append((l[0], l[2], sess[k], S[sess[k]] < l[2]))
    return pd.DataFrame(out, columns=['d', 'k', 'x', 'itm'])


def cap_test():
    head('1. live put notional cap')
    for name, nc in (('fixed $210,000', 210_000), ('quarterly = equity', 'q'), ('fixed $420,000', 420_000)):
        show(name, run(ncap=nc)[0])


def hit_test():
    head('2. strike from the empirical move quantile')
    b = data.bars('QQQ', start='2016-01-01').adj_close
    r5 = np.log(b.shift(-5) / b)                            # forward 5-session move (7 calendar days)
    rv = np.log(b).diff().rolling(20).std() * np.sqrt(5)
    z = r5 / rv
    for scaled in (False, True):
        for p in (0.15, 0.20, 0.25):
            q = pd.Series(np.nan, sess)
            for d in sess:
                past = (z if scaled else r5)[:d].iloc[:-5].iloc[-756:]    # moves fully realised by d
                q[d] = past.quantile(p) * (rv[d] if scaled else 1)
            pdx = pd.Series(np.nan, sess)
            for d in sess:
                g = t.surface(d, 'P', bt.rate.get(d, 0))
                if g is None or g.empty or np.isnan(q[d]):
                    continue
                g = g[g.dte == g.dte.unique()[np.argmin(np.abs(g.dte.unique() - 7))]]
                pdx[d] = abs(g.iloc[(g.strike - S[d] * np.exp(q[d])).abs().argmin()].delta)
            e, log = run(pd_=pdx.ffill().fillna(0.20).clip(0.05, 0.60))
            h = puts_of(log)
            show(f"{'RV-scaled' if scaled else 'raw'} p {p:.2f} (delta {pdx.median():.2f})", e)
            print(f"      ITM {h.itm.mean():.1%} of {len(h)}; by year " + ' '.join(f"{y}:{v:.0%}" for y, v in h.groupby(h.d.dt.year).itm.mean().items()))
    h = puts_of(log0)
    print(f"  final wheel ITM {h.itm.mean():.1%} of {len(h)}; by year " + ' '.join(f"{y}:{v:.0%}" for y, v in h.groupby(h.d.dt.year).itm.mean().items()))


def swap_test():
    head('3. bull put spread + call spread instead of the put (no assignment)')

    def sim(wing, cs):
        cash, pos, eq = CAP, None, {}
        for i, d in enumerate(sess):
            cash += cash * bt.rate.get(d, 0) / 252
            val = lambda p: p['n'] * 100 * (-max(p['kp'] - S[d], 0) + (max(p['kl'] - S[d], 0) if p['kl'] else 0)
                                           + (max(S[d] - p['c1'], 0) - max(S[d] - p['c2'], 0) if p['c1'] else 0))
            if pos and d >= pos['x']:
                cash += val(pos); pos = None
            if pos is None and not blk.get(d, False) and i + 1 < len(sess):
                ps = t.surface(d, 'P', bt.rate.get(d, 0))
                row = pick(ps, 0.20, 7, (0.10, 0.30), bt.cfg.costs)
                if row is not None:
                    n = int(cash // (row.strike * 100))
                    g = ps[ps.expiration == row.expiration]
                    lo = g.iloc[(g.strike - row.strike * (1 - wing)).abs().argmin()] if wing else None
                    cg = t.surface(d, 'C', bt.rate.get(d, 0))
                    cg = cg[cg.expiration == row.expiration] if cg is not None and cs else []
                    c1 = cg.iloc[(cg.strike - S[d]).abs().argmin()] if len(cg) else None
                    c2 = cg.iloc[(cg.strike - S[d] * (1 + cs)).abs().argmin()] if len(cg) else None
                    cash += n * 100 * (row.bid - (lo.ask if wing else 0) - (c1.ask - c2.bid if c1 is not None else 0))
                    k = np.searchsorted(sess, row.expiration, side='right') - 1
                    pos = dict(n=n, kp=row.strike, kl=lo.strike if wing else 0, c1=c1.strike if c1 is not None else 0,
                               c2=c2.strike if c1 is not None else 0, x=sess[min(max(k, i + 1), len(sess) - 1)])
            eq[d] = cash + (val(pos) if pos else 0)
        return pd.Series(eq)

    for wing, cs in ((0.05, 0.04), (0.10, 0.04), (0.10, 0.0), (0, 0.04), (0, 0.0)):
        show(f"put spread {wing:.0%} wide + call spread 0/{cs:.0%}" if wing else f"naked put, cash settled + call spread 0/{cs:.0%}", sim(wing, cs))



first = set(pd.Series(sess, sess).groupby(sess.to_period('M')).first())

def overlay(otm=0.05, dte=30, ratio=0.5, k=None, frac=0.5, gate=None, buy=1.0, hc=0.0, log=None):
    # buy: fill at bid + buy x spread (1 = ask, 0.5 = mid); hc: haircut on every bid we sell or mark at
    pnl, pos, prev, sold = pd.Series(0.0, sess), None, 0.0, 0
    for d in sess:
        s = t.surface(d, 'P', bt.rate.get(d, 0))
        mark = 0.0
        if pos is not None:
            if d >= pos['exp']:
                pnl[d] += max(pos['k'] - S[d], 0) * 100 * pos['n'] - prev; prev = 0.0
                log is not None and log.append((d, 'expired', pos, max(pos['k'] - S[d], 0))); pos = None
            else:
                m = s[(s.strike == pos['k']) & (s.expiration == pos['exp'])] if s is not None else []
                bid = m.iloc[0].bid * (1 - hc) if len(m) else None
                mark = bid * 100 * pos['n'] if bid is not None else prev
                if d in first:
                    log is not None and log.append((d, 'closed', pos, bid))
                    pnl[d] += mark - prev; pos = None; prev = mark = 0.0
                elif k and bid is not None and not pos['took'] and bid >= k * pos['cost']:   # take frac at the bid
                    cut = max(1, round(frac * pos['n'])); pos['n'] -= cut; pos['took'] = True; sold += 1
                    log is not None and log.append((d, f'sold {cut} at {bid / pos["cost"]:.1f}x', dict(pos, n=cut), bid))
                    pnl[d] += mark - prev; prev = mark = bid * 100 * pos['n']
                    if not pos['n']:
                        pos = None
        if d in first and pos is None and s is not None and (gate is None or gate[d]):
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]
            n = max(1, round(ratio * e0[d] / (100 * S[d])))
            px = c.bid + buy * (c.ask - c.bid)
            pos = dict(k=c.strike, exp=c.expiration, n=n, cost=px, took=False); pnl[d] -= px * 100 * n
            mark = c.bid * (1 - hc) * 100 * n
            log is not None and log.append((d, 'bought put', pos, px))
        if pos is not None:
            pnl[d] += mark - prev; prev = mark
    return pnl.cumsum(), sold


def hedge_test():
    head('4. partial profit on the monthly crash put')
    grid = ((None, 0, 0.05), (2, 0.5, 0.05), (3, 0.5, 0.05), (2, 1.0, 0.05))
    if os.environ.get('GRID'):   # robustness of the 3x lead: neighbouring k / frac / OTM
        grid = ((1.5, 0.5, 0.05), (2.5, 0.5, 0.05), (4, 0.5, 0.05), (5, 0.5, 0.05), (3, 0.33, 0.05), (3, 0.67, 0.05),
                (None, 0, 0.03), (3, 0.5, 0.03), (None, 0, 0.10), (3, 0.5, 0.10))
    if os.environ.get('OTM'):    # OTM sweep, hold vs sell half at 3x
        grid = tuple((k, f, o) for o in (0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.10) for k, f in ((None, 0), (3, 0.5)))
    if os.environ.get('PAGE'):   # chart JSON for the QQQ wheel page's crash-put tab (chart_html.py, then a tab in qqq_wheel.html)
        lg = []; h, sold = overlay(otm=0.02, k=3, frac=0.5, log=lg); hh, _ = overlay(otm=0.02)
        e1, e2 = e0 + h, e0 + hh
        st = lambda e: {**stats(e), 'cagr 2020-23': stats(e[IS])['cagr'], 'cagr 2024+': stats(e[OOS])['cagr']}
        tr = [[str(d.date()), a, float(p['k']), None if x is None else float(x), str(p['exp'].date()), float(e1[d]),
               f"{p['n']} contracts, strike {p['k']:g} exp {p['exp'].date()}, " +
               (f"paid {x:.2f} (ask)" if a == 'bought put' else f"sold at {x:.2f} vs cost {p['cost']:.2f}" if x is not None else 'no quote')]
              for d, a, p, x in lg]
        yr = ''.join(f"<tr><td>{y}</td><td>{(yret(e1, y) - yret(e0, y)) * 100:+.2f}%</td></tr>"
                     for y in sorted(set(sess.year)))
        desc = f"""<p><b>Idea.</b> Insurance next to the live QQQ wheel (no wheel rule changes): one ~30-day QQQ put a little under spot,
bought every month. It costs about 1 point of CAGR a year and pays in sharp drops; selling half once it has tripled banks part of the crash gain.</p>
<p><b>Rule.</b> First session of each month, 15:30-15:45: buy the QQQ put ~30 days out, strike nearest 0.98 x spot, contracts = round(0.5 x account / (100 x QQQ)),
limit at mid then walk to the ask (backtest pays the ask). If its bid reaches 3x cost, sell half at the bid (once). At the next month's first session sell the rest
at the bid and buy the new put; if it expires first it settles at intrinsic. Marked at the bid.</p>
<p><b>Result (CAGR / Sharpe / max DD, 2020-03 to now, real chains).</b> Wheel 31.28 / 1.83 / -9.56. + 2% put held 29.44 / 1.89 / -7.70.
+ 2% put, half at 3x 30.50 / 1.94 / -7.69 (IS 1.96, OOS 1.96), edge +4.93 vs plain wheel at the same DD. {sold} takes.</p>
<p><b>Strike.</b> Sharpe rises toward ATM in both halves: 0% 2.00, 1% 1.98, 2% 1.94, 3% 1.91, 5% 1.90, 10% 1.84 (half at 3x). 2% best edge and DD.</p>
<p><b>Size / take.</b> x0.5 best (x1.0 Sharpe 1.78). Take 2x-5x edge +3.6..+6.4 (2.5x best), sell 33-67% all +4.2..+4.4; selling 100% loses the DD cut.</p>
<p><b>Fills.</b> Selling 5% under the bid edge +3.94, 10% under +2.21 (1% OTM only +0.19): use 2%.</p>
<p><b>Walk-forward.</b> Re-picking strike/take each year on past data 2021+ Sharpe 1.83 vs fixed 2% 1.93 vs wheel 1.78: keep it fixed.</p>
<p><b>Long crashes (synthetic 1999+ wheel, Black-Scholes, no spread).</b> Max DD 1999+ -35.6 -> -14.7 held / -18.9 half at 3x; dot-com -30.9 -> -13.7 / -16.2;
GFC -18.4 -> -7.5 / -11.6. From 2020-01 (before COVID): DD -17.6 -> -8.5 / -9.9 at ~equal CAGR. In long bear markets holding beats the take.</p>
<p><b>Risk.</b> 14-21 takes, mostly 2020 and 2022. Overlay P&amp;L not compounded on itself; margin with the wheel not modelled.</p>
<p><b>By year (wheel + put minus wheel, return points).</b></p><table><tr><th>year</th><th>diff</th></tr>{{yr}}</table>
<p>Source: <code>engine/experiments/wheel_ten.py hedge</code> (PAGE=1, OTM=1, SIZE=1, FILL=1, WF=1), <code>wheel_crash_put_synth.py</code>, RESEARCH_LOG 2026-12-16.
Status: lead, not in live.</p>""".replace('{yr}', yr)
        _tmp = str('engine/reports/qqq_wheel_crashput_chart.json') + ".tmp"
        json.dump(dict(desc=desc, title='QQQ wheel + monthly 2% OTM 30-day crash put (x0.5 notional, half sold at 3x), 2020-03 to now',
                       note=f'{len(lg)} put events. Marker = put bought / sold / closed at its strike.',
                       stats={'wheel + put, half at 3x': st(e1), 'wheel': st(e0), 'wheel + put held': st(e2)},
                       dates=[str(d.date()) for d in sess],
                       equity={'wheel + put, half at 3x': list(e1.values), 'wheel': list(e0.values), 'wheel + put held': list(e2.values)},
                       names={'QQQ': dict(px=list(S.reindex(sess).values), trades=tr, shade=[0] * len(sess), panels=[])}),
                  open(_tmp, 'w'), default=float)
        os.replace(_tmp, 'engine/reports/qqq_wheel_crashput_chart.json')
        return
    if os.environ.get('SIZE'):   # size / take level / take share around the 1-2% lead
        grid = tuple(dict(otm=o, ratio=r, k=k, frac=fr) for o in (0.01, 0.02) for r, k, fr in
                     [(r, 3, 0.5) for r in (0.25, 0.75, 1.0)] + [(0.5, k, 0.5) for k in (2, 2.5, 4, 5)] +
                     [(0.5, 3, fr) for fr in (0.33, 0.67, 1.0)])
        for g in grid:
            h, sold = overlay(**g)
            show(f"{g['otm']:.0%} x{g['ratio']}, {g['frac']:.0%} at {g['k']}x ({sold})", e0 + h)
        return
    if os.environ.get('FILL'):   # fills: buy at mid / ask, sell 5-10% under the bid (crash spreads)
        for o in (0.01, 0.02):
            for buy, hc in ((0.5, 0), (1, 0.05), (1, 0.10), (0.5, 0.10)):
                h, sold = overlay(otm=o, k=3, frac=0.5, buy=buy, hc=hc)
                show(f"{o:.0%} 50% at 3x, buy {'mid' if buy < 1 else 'ask'}, bid -{hc:.0%}", e0 + h)
        return
    if os.environ.get('WF'):     # walk-forward: each year use the best-Sharpe (otm, k) on all earlier years
        cand = {(o, k): overlay(otm=o, k=k, frac=0.5 if k else 0)[0] for o in (0, 0.01, 0.02, 0.03, 0.05)
                for k in (None, 2, 3, 4)}
        # shortcut: a year's first session also closes the prior year's put under the new pick; one day a year
        out, pick_ = pd.Series(0.0, sess), {}
        for y in range(2021, sess[-1].year + 1):
            tr = slice(None, f'{y - 1}-12-31')
            best = max(cand, key=lambda c: stats((e0 + cand[c])[tr])['sharpe']); pick_[y] = best
            yr = sess.year == y
            out[yr] = cand[best].diff().fillna(cand[best]).values[yr]
        print('  picks', {y: f'{o:.0%}/{k}x' for y, (o, k) in pick_.items()})
        w = e0 + out.cumsum(); fx = e0 + cand[(0.02, 3)]
        show('walk-forward pick, 2021+', w['2020-12-31':]); show('fixed 2% 50% at 3x, 2021+', fx['2020-12-31':])   # from the 2020 year-end close
        show('plain wheel, 2021+', e0['2020-12-31':])
        return
    for k, frac, otm in grid:
        h, sold = overlay(otm=otm, k=k, frac=frac)
        show(f'{otm:.0%} OTM 30d x0.5' + (f", sell {frac:.0%} at {k}x ({sold} times)" if k else ''), e0 + h)
    if os.environ.get('SEL'):    # buy the put only in some months, decided at that month's first close
        fr = lambda k, lag=7: (x := data.fred(k)).set_axis(x.index + pd.Timedelta(days=lag)).reindex(sess, method='ffill')
        vxn = fr('VXNCLS', 1)
        liq = fr('WALCL') - fr('RRPONTSYD') * 1000 - fr('WTREGEN')
        q = data.bars('QQQ', start='2016-01-01').adj_close; q.index = pd.DatetimeIndex(q.index)
        q, sma, ath = (x.reindex(sess, method='ffill') for x in (q, q.rolling(200).mean(), q.cummax()))
        vmed = (x := data.fred('VXNCLS')).rolling(252).median().set_axis(x.index + pd.Timedelta(days=1)).reindex(sess, method='ffill')
        gates = {'VXN below 1y median (cheap)': vxn < vmed,
                 'QQQ below 200d SMA': q < sma,
                 'QQQ within 3% of ATH': q >= 0.97 * ath,
                 'net liquidity 4w down': liq < liq.shift(20)}
        for name, g in gates.items():
            for neg in (False, True):
                gg = ~g if neg else g
                h, sold = overlay(otm=0.03, k=3, frac=0.5, gate=gg)
                show(f"3% OTM, 50% at 3x, only {'NOT ' if neg else ''}{name} ({int(gg[list(first)].sum())} mo)", e0 + h)


def d50_test():
    head('5. debit put spread once the short put reaches 0.50 delta')
    opens, i = [], 0
    for j, l in enumerate(log0):
        if l[1] == 'sold P':
            k = np.searchsorted(sess, l[4], side='right') - 1
            end = next((m[0] for m in log0[j + 1:] if m[1] in ('rolled', 'assigned')), sess[k])
            opens.append(dict(f=l[0], k=l[2], exp=l[4], end=min(pd.Timestamp(end), sess[k]), n=int(e0[l[0]] // (l[2] * 100))))

    def q(d, k, exp):
        g = t.surface(d, 'P', bt.rate.get(d, 0))
        m = g[(g.strike == k) & (g.expiration == exp)] if g is not None else []
        return m.iloc[0] if len(m) else None

    def overlay(w, ratio):
        pnl, n_on = pd.Series(0.0, sess), 0
        for o in opens:
            days = sess[(sess >= o['f']) & (sess <= o['end'])]
            h = None
            for a, d in enumerate(days):
                if h and d == days[-1] and d >= o['end'] and pd.Timestamp(o['exp']) <= d + pd.Timedelta(days=3):  # expiry: intrinsic
                    pnl[d] += h['n'] * 100 * (max(h['kl'] - S[d], 0) - max(h['ks'] - S[d], 0)); h = None; continue
                sp = q(d, o['k'], o['exp'])
                nxt = sess[sess > d][:1]
                if not len(nxt) or (sp is None and not (h and d == days[-1])):   # last day: close the spread even without a short-put quote
                    continue
                if h is None and abs(sp.delta) >= 0.5 and d < days[-1]:
                    g = t.surface(nxt[0], 'P', bt.rate.get(nxt[0], 0)); g = g[g.expiration == o['exp']] if g is not None else []
                    lo = g[g.strike == o['k']]
                    if len(lo):
                        sh = g.iloc[(g.strike - o['k'] * (1 - w)).abs().argmin()]
                        h = dict(kl=o['k'], ks=sh.strike, n=max(1, round(ratio * o['n'])))
                        pnl[nxt[0]] -= h['n'] * 100 * (lo.iloc[0].ask - sh.bid); n_on += 1
                elif h and (d == days[-1] or abs(sp.delta) < 0.30):     # recovered or the wheel left the put: close
                    a1, a2 = q(nxt[0], h['kl'], o['exp']), q(nxt[0], h['ks'], o['exp'])
                    if a1 is not None and a2 is not None:
                        pnl[nxt[0]] += h['n'] * 100 * (a1.bid - a2.ask)
                    else:
                        pnl[nxt[0]] += h['n'] * 100 * (max(h['kl'] - S[nxt[0]], 0) - max(h['ks'] - S[nxt[0]], 0))
                    h = None
        return pnl.cumsum(), n_on

    for w in (0.03, 0.05):
        for ratio in (0.5, 1.0):
            h, n_on = overlay(w, ratio)
            show(f"long at strike, short {w:.0%} lower x{ratio} ({n_on})", e0 + h)
            print(f"      hedge P&L ${h.iloc[-1]:,.0f}, 2020-03..04 ${h['2020-04-30'] - h[:'2020-03-02'].iloc[-1]:,.0f}, 2022 ${h['2022-12-30'] - h['2021-12-31']:,.0f}")


def tom_test():
    head('10. no new call around month end')
    m = pd.Series(sess, sess).groupby(sess.to_period('M'))
    pos, rpos = m.cumcount(), m.cumcount(ascending=False).where(sess < sess[-1].to_period('M').start_time, 99)   # partial last month: no month end yet
    win = (pos < 3) | (rpos < 3)
    sold_c = [l[0] for l in log0 if l[1] == 'sold C']
    print(f"  calls sold {len(sold_c)}, in window {sum(win.get(pd.Timestamp(d), False) for d in sold_c)}")
    show('calls deferred last 3 / first 3', run(calls=calls & ~win.reindex(calls.index, fill_value=False))[0])
    show('calls only in that window', run(calls=calls & win.reindex(calls.index, fill_value=False))[0])


if __name__ == '__main__':
    tests = dict(cap=cap_test, hit=hit_test, swap=swap_test, hedge=hedge_test, d50=d50_test, tom=tom_test)
    for name in sys.argv[1:] or tests:
        tests[name]()

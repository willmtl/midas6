"""Four option ideas on the Mag 7 not tested before (ThetaData EOD closing bid/ask, mispricing.py conventions: sell at the
bid, buy at the ask, held to expiry and settled at intrinsic, % of spot; IS < 2024, OOS 2024+).
 xsec - do option prices predict the stock? Weekly, rank the 7 by put skew (25d put IV - ATM IV) and by the ATM call-put
        IV spread (Cremers-Weinbaum); next 5 sessions' return of the top name vs equal weight, and top minus bottom.
        Signal at d's close, held d+1 close to d+6 close (no costs; a weekly switch costs ~10 bp round trip).
 vrp  - cross-sectional vol premium: weekly, daily-hedged short ATM ~30 DTE straddle (hedged_vrp.trades) on the name
        with the highest ATM IV / 20d realized vol vs the lowest vs all; split by an earnings report inside the trade.
 cal  - ATM calendar (short ~30d, long ~58d straddle, held 10 sessions, mispricing.term) on the Mag 7 by front/back
        IV ratio, split by where the next earnings report falls (none to the back expiry / front / back only).
 cc   - shares + ~30 DTE 25d call sold at the bid only when ATM IV rank (pct of its own past 252 sessions) is high,
        one cycle at a time, vs buy-hold and always-sell. Cycle returns (no daily marks), per name and averaged.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/mag7_options.py [xsec vrp cal cc]"""
import sys
import numpy as np
import pandas as pd
from engine import data, vol
from engine.events import report_sessions
from engine.experiments.mispricing import MEGA, stats, show, splits, spans_split, term
from engine.experiments.hedged_vrp import legs, trades

OOS = pd.Timestamp('2024-01-01')
L = {tk: legs(tk) for tk in MEGA}             # a (ATM), p (25d put), c (25d call), bars; ~30 DTE, daily


def reports(tk):
    """Report sessions (first close trading on the news) as timestamps."""
    b, e = L[tk][3], data.earnings(tk)
    return b.index[report_sessions(zip(e.report_date, e.when), [s.date() for s in b.index])]


def signals():
    rows = []
    for tk, (a, p, c, b) in L.items():
        atm = (a.ivc + a.ivp) / 2
        rv = vol.rv(b.adj_close).reindex(a.index)
        fwd = (b.adj_close.shift(-6) / b.adj_close.shift(-1) - 1).reindex(a.index)
        rows.append(pd.DataFrame(dict(tk=tk, skew=p.ivp - atm, cp=a.ivc - a.ivp, ivrv=atm / rv, fwd=fwd * 100)))
    return pd.concat(rows).rename_axis('date').reset_index()


def xsec():
    s = signals().dropna()
    days = sorted(set(s.date[s.groupby('date').tk.transform('size') == len(MEGA)]))[::5]
    s = s[s.date.isin(days)]
    s['ex'] = s.fwd - s.groupby('date').fwd.transform('mean')
    rows = []
    for sig, best in (('skew', 'low'), ('cp', 'high'), ('ivrv', 'low')):
        r = s.groupby('date')[sig].rank(ascending=best == 'low')     # 1 = name the signal favours
        top, bot = s[r == 1].set_index('date').ex, s[r == len(MEGA)].set_index('date').ex
        for lab, x in (('top vs EW', top), ('top - bottom', top - bot)):
            for per, m in (('all', x.index > '1900'), ('IS', x.index < OOS), ('OOS', x.index >= OOS)):
                rows.append(dict(test=f'{sig} ({best} best) {lab} {per}', **stats(x[m], years=(x[m].index[-1] - x[m].index[0]).days / 365)))
    show('xsec: next-week excess return (% / week) of the name each option signal favours', rows)


def vrp():
    s = signals().dropna(subset=['ivrv'])
    days = sorted(set(s.date))[::5]
    t = pd.concat([pd.DataFrame(trades(tk, [d for d in days if d in a.index], a, p, c, b, ('straddle',)))
                   for tk, (a, p, c, b) in L.items()])
    t = t.merge(s[['tk', 'date', 'ivrv']], on=['tk', 'date']).dropna(subset=['straddle'])
    exp = {tk: L[tk][0].expiration for tk in MEGA}
    rep = {tk: reports(tk) for tk in MEGA}
    t['earn'] = [((rep[k] > d) & (rep[k] <= exp[k][d])).any() for k, d in zip(t.tk, t.date)]
    t['rk'] = t.groupby('date').ivrv.rank(ascending=False)
    n = t.groupby('date').tk.transform('size')
    rows = []
    for lab, m in (('all', t.rk > 0), ('highest IV/RV', t.rk == 1), ('lowest IV/RV', t.rk == n), ('IV/RV > 1.2', t.ivrv > 1.2)):
        for e, me in (('', t.rk > 0), (' no earnings', ~t.earn), (' earnings', t.earn)):
            x = t[m & me]
            rows.append(dict(trade=lab + e, mid=x.straddle_mid.mean(), **stats(x.straddle, overlap=4),
                             OOS=x.straddle[x.date >= OOS].mean()))
    show('vrp: hedged short ~30 DTE ATM straddle, weekly entries (% of spot per trade; mid = gross)', rows)
    print(t.groupby('tk').straddle.agg(['size', 'mean']).round(3).T.to_string())


def cal():
    t = term(tks=MEGA)
    rep = {tk: reports(tk) for tk in MEGA}
    inn = lambda k, lo, hi: ((rep[k] > lo) & (rep[k] <= hi)).any()
    t['where'] = ['front' if inn(k, d, f) else 'back only' if inn(k, f, bk) else 'none'
                  for k, d, f, bk in zip(t.tk, t.date, t.expiration, t.expiration_b)]
    rows = []
    for w, g in t.groupby('where'):
        for lab, m in (('all', g.ratio > 0), ('ratio < 0.90', g.ratio < .9), ('0.90-1.00', g.ratio.between(.9, 1)),
                       ('> 1.00 (inverted)', g.ratio > 1), ('> 1.10', g.ratio > 1.1)):
            x = g[m]
            rows.append(dict(bucket=f'{w}: {lab}', pnl_mid=x.pnl_mid.mean(), **stats(x.pnl, overlap=10),
                             OOS=x.pnl[x.date >= OOS].mean()))
    show('cal: Mag 7 calendar by front/back IV ratio and next report (% of spot, held 10 sessions)', rows)


def cc():
    rule = {'buy-hold': lambda r: False, 'always': lambda r: True, 'IV rank > 0.5': lambda r: r > .5,
            'IV rank > 0.7': lambda r: r > .7, 'IV rank > 0.9': lambda r: r > .9}
    rows = []
    for tk, (a, p, c, b) in L.items():
        atm = (a.ivc + a.ivp) / 2
        rank = atm.rolling(252, min_periods=126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
        sp, ac = splits(tk), b.adj_close
        for name, f in rule.items():
            d, eq, rets = rank.first_valid_index(), [1.0], []
            while d is not None and (exp := c.expiration[d]) <= b.index[-1]:
                end = b.index[b.index.searchsorted(exp, 'right') - 1]
                S, K = c.S[d], c.strike[d]
                opt = (c.Cb[d] - max(b.close[end] - K, 0)) / S if f(rank[d]) and not spans_split(sp, d, end) else 0.0
                rets.append(ac[end] / ac[d] - 1 + opt)
                eq.append(eq[-1] * (1 + rets[-1]))
                nxt = c.index[c.index >= end]      # next call sold at this expiry's close
                d = nxt[0] if len(nxt) else None
            eq, yrs = np.array(eq), (end - rank.first_valid_index()).days / 365
            rows.append(dict(tk=tk, rule=name, cagr=(eq[-1] ** (1 / yrs) - 1) * 100,
                             sharpe=np.mean(rets) / np.std(rets) * np.sqrt(len(rets) / yrs),
                             dd=(eq / np.maximum.accumulate(eq) - 1).min() * 100))
    r = pd.DataFrame(rows)
    show('cc: Mag 7 shares + 25d ~30 DTE call sold by IV rank, mean of the 7 names (cycle returns)',
         r.groupby('rule', sort=False)[['cagr', 'sharpe', 'dd']].mean().reset_index().to_dict('records'))
    print(r.pivot(index='tk', columns='rule', values='cagr')[list(rule)].round(1).to_string())


if __name__ == '__main__':
    for job in sys.argv[1:] or ('xsec', 'vrp', 'cal', 'cc'):
        globals()[job]()

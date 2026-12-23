# GLD vs IAU for the same gold call spread (List 6 #10). On the first Wednesday of each month 2020+, at 15:50: a ~30-day
# call spread, long the strike nearest spot, short the strike nearest +5% (each fund's own strike grid), expiry = first
# common-ish monthly >= 25 days (each fund's own first expiry >= 25 days). Cost of execution = (ask - mid) on the long +
# (mid - bid) on the short, round trip x2, + $0.65/contract/leg x2, per $ of net-delta gold notional. Whole-contract
# rounding: contracts for a $10k / $50k delta-notional target, error = |achieved - target| / target.
# Compares always-GLD, always-IAU and picking the cheaper executable spread each month. No gold signal is needed: the
# choice only changes cost. Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.gld_iau_spread_choice fetch`.
# Output: engine/reports/gld_iau_spread_choice.txt, rows _rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import expirations
NY, FEE = 'America/New_York', .65
CAL = D.bars('GLD', '2019-12-01').index
DAYS = [d for d in CAL[CAL >= "2020-01-01"] if d.dayofweek == 2 and d.day <= 7]   # first Wednesday of each month
def exp(t, d):
    ex = pd.to_datetime(expirations(t).expiration).drop_duplicates().sort_values(); e = ex[ex >= d + pd.Timedelta(days=25)]
    return e.iloc[0] if len(e) else None
def calls(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == 'C') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))].set_index('strike')
def spot(t, d):
    b = D.bars_5m(t, str(d.date())); return b.open.iloc[-2] if len(b) >= 2 else np.nan
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    for d in DAYS:
        for t in ('GLD', 'IAU'):
            try:
                e = exp(t, d)
                if e is not None: calls(t, d, e); spot(t, d)
            except Exception as err: print('skip', t, d.date(), err, flush=True)
        print(d.date(), flush=True)
    print('done'); sys.exit()
rows = []
for d in DAYS:
    for t in ('GLD', 'IAU'):
        e = exp(t, d); q = calls(t, d, e) if e is not None else None; s = spot(t, d)
        if q is None or not np.isfinite(s): continue
        q = q[(q.bid > 0) & (q.ask > q.bid)]
        if len(q) < 3: continue
        kl = q.index[np.abs(q.index - s).argmin()]; ks = q.index[np.abs(q.index - 1.05 * s).argmin()]
        if ks <= kl: continue
        T = (e - d).days / 365; mid = (q.bid + q.ask) / 2
        dl = lambda k: float(bs_delta(s, k, T, implied_vol(mid[k], s, k, T, 'C'), 'C'))
        nd = dl(kl) - dl(ks)
        if not nd > 0: continue
        half = (q.ask[kl] - mid[kl]) + (mid[ks] - q.bid[ks])          # per share, one way
        cost = (2 * half + 4 * FEE / 100) / (nd * s)                    # round trip, per $ of delta notional
        r = dict(d=d, t=t, e=e, s=s, kl=kl / s - 1, ks=ks / s - 1, nd=nd, debit=(q.ask[kl] - q.bid[ks]) / s, cost=cost)
        for B in (1e4, 5e4):
            n = max(1, round(B / (nd * s * 100))); r[f'err{int(B / 1e3)}k'] = abs(n * nd * s * 100 - B) / B
        rows.append(r)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/gld_iau_spread_choice_rows.csv', index=False)
W = R.pivot_table(index='d', columns='t', values=['cost', 'err10k', 'err50k', 'ks', 'debit']).dropna()
best = W['cost'].min(1); oos = W.index >= '2024-01-01'
out = [f'months with both funds quoted: {len(W)} (GLD rows {(R.t == "GLD").sum()}, IAU rows {(R.t == "IAU").sum()})',
       'cost = round-trip half-spreads + $0.65/contract/leg, % of net-delta gold notional; ATM / +5% call spread ~30d at 15:50']
for n, v in (('always GLD', W['cost']['GLD']), ('always IAU', W['cost']['IAU']), ('cheaper each month', best)):
    v = v * 100
    out.append(f'{n:19s} median {v.median():.3f}% mean {v.mean():.3f}% p90 {v.quantile(.9):.3f}% | IS median {v[~oos].median():.3f} OOS median {v[oos].median():.3f}')
out.append(f'IAU cheaper in {(W["cost"]["IAU"] < W["cost"]["GLD"]).mean():.0%} of months; saving of cheaper vs always GLD: median {(W["cost"]["GLD"] - best).median() * 1e4:.1f} bp, '
           f'mean {(W["cost"]["GLD"] - best).mean() * 1e4:.1f} bp, p90 {(W["cost"]["GLD"] - best).quantile(.9) * 1e4:.1f} bp per round trip')
out.append(f'short strike achieved (target +5%): GLD median {W["ks"]["GLD"].median():+.2%}, IAU median {W["ks"]["IAU"].median():+.2%}; '
           f'debit % of spot GLD {W["debit"]["GLD"].median():.2%} IAU {W["debit"]["IAU"].median():.2%}')
for b in ('10k', '50k'):
    out.append(f'whole-contract rounding error at ${b} delta notional: GLD median {W["err" + b]["GLD"].median():.1%} p90 {W["err" + b]["GLD"].quantile(.9):.1%} | '
               f'IAU median {W["err" + b]["IAU"].median():.1%} p90 {W["err" + b]["IAU"].quantile(.9):.1%}')
print('\n'.join(out)); open('engine/reports/gld_iau_spread_choice.txt', 'w').write('\n'.join(out) + '\n')

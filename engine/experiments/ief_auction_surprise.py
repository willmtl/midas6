"""Treasury auction surprise: results are public at 13:00 ET. Does a large first move (13:00 -> 13:05 and 13:00 -> 13:30,
Polygon 5m bars, raw prices) continue or reverse? Follow-through measured in the move's direction (+ = continuation):
13:30 -> 16:00 same day, then 16:00 d -> close d+1 and d+3 (daily total return incl. distributions).
Auctions: fiscaldata auctions_query (engine/.cache/treasury/auctions_full.json), coupon Notes/Bonds, no TIPS/FRN, 2016-06+.
Sets: 10-year (incl. 9-Year reopenings) -> IEF; 30-year (incl. 29-Year) -> TLT; every coupon auction -> IEF.
Surprise also from the auction itself: bid-to-cover and dealer takedown vs the trailing 6 auctions of the same term.
Placebo: the same windows on 400 random non-auction sessions. IS 2017-23, OOS 2024+ (Polygon has no 5m before ~2016-12).
  deck-stack exec backend -- timeout 2h python -m engine.experiments.ief_auction_surprise"""
import json, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.income_etfs import total_return

A = pd.DataFrame(json.load(open('engine/.cache/treasury/auctions_full.json'))['data'])
A = A[(A.inflation_index_security != 'Yes') & A.security_term.str.contains('Year')].copy()
A['d'] = pd.to_datetime(A.auction_date); A = A[A.d >= '2016-06-01']
for c in ('bid_to_cover_ratio', 'primary_dealer_accepted', 'total_accepted'): A[c] = pd.to_numeric(A[c], errors='coerce')
A['term'] = A.security_term.str.extract(r'^(\d+)-Year')[0].astype(int)
A['term'] = A.term.replace({9: 10, 29: 30, 19: 20})
A = A.sort_values('d'); A['dealer'] = A.primary_dealer_accepted / A.total_accepted
for c in ('bid_to_cover_ratio', 'dealer'):   # vs the trailing 6 auctions of the same term
    A[c + '_x'] = A[c] - A.groupby('term')[c].transform(lambda s: s.shift(1).rolling(6, min_periods=3).mean())
SETS = {'10y->IEF': ('IEF', A[A.term == 10]), '30y->TLT': ('TLT', A[A.term == 30]), 'all->IEF': ('IEF', A)}

def px(tk, d):
    try: b = D.bars_5m(tk, str(d.date()))
    except Exception: return None   # Polygon refuses days older than its ~10-year window
    if len(b) < 70: return None   # half days / gaps
    at = lambda hm: b.close.asof(pd.Timestamp(f'{d.date()} {hm}').tz_localize('America/New_York') - pd.Timedelta('5min'))
    return dict(p13=at('13:00'), p1305=at('13:05'), p1330=at('13:30'), p16=b.close.iloc[-1])

def rows(tk, days):
    tr = total_return(tk, '2016-01-01')[0]; out = []
    for d in days:
        if d not in tr.index: continue
        k = tr.index.get_loc(d)
        if k + 3 >= len(tr): continue
        p = px(tk, d)
        if p is None or not all(np.isfinite(list(p.values()))): continue
        out.append(dict(d=d, m5=p['p1305'] / p['p13'] - 1, m30=p['p1330'] / p['p13'] - 1, aft=p['p16'] / p['p1330'] - 1,
                        n1=tr.iloc[k + 1] / tr.iloc[k] - 1, n3=tr.iloc[k + 3] / tr.iloc[k] - 1))
    return pd.DataFrame(out)

def line(lab, x):
    x = x.dropna() * 1e4
    if len(x) < 5: return f'    {lab:22s} n {len(x)}'
    top = x.abs().nlargest(max(1, len(x) // 20)).index
    return (f'    {lab:22s} n {len(x):3d} mean {x.mean():+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.2f} median {x.median():+6.1f} '
            f'win {(x > 0).mean():.0%} ex-top5%|x| {x.drop(top).mean():+6.1f}')

def report(R, lab):
    out = [f'\n== {lab}: n {len(R)}']
    for sig in ('m5', 'm30'):
        s = np.sign(R[sig]); big = R[sig].abs() >= R[sig].abs().quantile(2 / 3)
        for grp, g in (('all', R.index == R.index), ('top third |move|', big)):
            out.append(f'  first move {sig}, {grp} (|move| cut {R[sig].abs().quantile(2 / 3) * 1e4:.1f}bp)' if grp != 'all' else f'  first move {sig}, all')
            for w in (('aft', '13:30->16:00'), ('n1', 'close->d+1')) if sig == 'm5' else (('aft', '13:30->16:00'), ('n1', 'close->d+1'), ('n3', 'close->d+3')):
                f = (s * R[w[0]])[g]
                out.append(line(w[1], f))
                if 'd' in R and grp != 'all':
                    oos = R.d[g] >= '2024-01-01'
                    out.append(line('  IS', f[~oos]) + '\n' + line('  OOS', f[oos]))
    return out

out = []
for name, (tk, a) in SETS.items():
    R = rows(tk, sorted(set(a.d)))
    R = R.merge(a.groupby('d')[['bid_to_cover_ratio_x', 'dealer_x']].mean(), left_on='d', right_index=True, how='left')
    out += report(R, name + ' auctions')
    # auction-statistic surprise: weak = low bid-to-cover or high dealer takedown -> price down expected
    for c, sgn in (('bid_to_cover_ratio_x', 1), ('dealer_x', -1)):
        z = R[c] * sgn; s = np.sign(z); big = z.abs() >= z.abs().quantile(2 / 3)
        out.append(f'  auction stat {c} (strong = +), top third |surprise|: does price follow?')
        for w, lab in (('m30', '13:00->13:30'), ('aft', '13:30->16:00'), ('n1', 'close->d+1'), ('n3', 'close->d+3')):
            out.append(line(lab, (s * R[w])[big]))
    if name != 'all->IEF':
        cal = total_return(tk, '2016-06-01')[0].index
        rng = np.random.default_rng(0); pool = cal[~cal.isin(A.d) & (cal < cal[-4])]
        P = rows(tk, sorted(pd.to_datetime(rng.choice(pool[pool >= '2017-01-01'], 400, replace=False))))
        out += report(P, name.split('->')[1] + ' placebo (400 random non-auction days)')
print('\n'.join(out))
open('engine/reports/ief_auction_surprise.txt', 'w').write('\n'.join(out) + '\n')

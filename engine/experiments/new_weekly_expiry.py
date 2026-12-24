# New weekly expirations on an ETF: when each expiry weekday first appeared (QQQ, SPY, IWM), whether volume and quoted
# spreads moved away from the incumbent expiries, and whether the wheel's ~7-DTE choice still lands on liquid contracts.
# Volume: chain_eod (DTE <= 10); spreads: chain_1550 ~3% OTM puts 6-8 DTE ((ask-bid)/mid), the wheel's 0.20-delta area.
# Output: stdout (saved as engine/reports/new_weekly_expiry.txt)
import glob, numpy as np, pandas as pd

def load(kind, tk, y):
    fs = sorted(f for f in glob.glob(f'engine/.cache/{kind}/{tk}/{y}*.parquet') if 'dte' not in f)
    return pd.read_parquet(fs[-1]) if fs else None

def closes(tk):
    f = max(glob.glob(f'engine/.cache/bars/{tk}_2019-01-01_*.parquet') or glob.glob(f'engine/.cache/bars/{tk}_*.parquet'),
            key=lambda f: f.rsplit('_', 1)[1])
    return pd.read_parquet(f)['close']

WD = 'MTWRF'
out = []
for tk in ('QQQ', 'SPY', 'IWM'):
    c = closes(tk)
    E = pd.concat([x for y in range(2020, 2027) if (x := load('chain_eod', tk, y)) is not None], ignore_index=True)
    E['date'], E['expiration'] = pd.to_datetime(E.date), pd.to_datetime(E.expiration)
    E['dte'] = (E.expiration - E.date).dt.days
    E = E[(E.dte >= 0) & (E.dte <= 10)]
    E['wd'] = E.expiration.dt.weekday.map(dict(enumerate(WD)))
    # first session on which each expiry weekday is listed within the next 7 days, kept for good (>= 90% of later sessions)
    lst = E[E.dte.between(1, 7)].groupby('date').wd.agg(lambda s: ''.join(sorted(set(s), key=WD.index)))
    first = {}
    for w in WD:
        has = lst.str.contains(w)
        for d in has.index[has]:
            if has[d:].mean() >= 0.9:
                first[w] = d; break
    out.append(f'== {tk}: first session with each expiry weekday listed for good: ' +
               ', '.join(f'{w} {first[w]:%Y-%m-%d}' if w in first and first[w] > lst.index[0] else f'{w} <= start' for w in WD))
    adds = sorted({d for w, d in first.items() if d > lst.index[0] + pd.Timedelta(days=30)})
    # group additions that land within 30 days of each other
    ev = []
    for d in adds:
        if not ev or (d - ev[-1]).days > 30:
            ev.append(d)
    vol = E.groupby(['date', 'wd']).volume.sum().unstack(fill_value=0)
    Q = pd.concat([x for y in range(2020, 2027) if (x := load('chain_1550', tk, y)) is not None], ignore_index=True)
    Q['date'], Q['expiration'] = pd.to_datetime(Q.date), pd.to_datetime(Q.expiration)
    Q = Q[(Q.right == 'P') & (Q.bid > 0) & (Q.ask > Q.bid) & (Q.expiration - Q.date).dt.days.between(6, 8)]
    Q = Q.join(c.rename('spot'), on='date').dropna(subset=['spot'])
    Q = Q[(Q.strike / Q.spot - 0.97).abs() < 0.006]
    Q['spr'] = (Q.ask - Q.bid) / ((Q.ask + Q.bid) / 2) * 100
    Q['prem'] = (Q.ask + Q.bid) / 2 / Q.spot * 100 / (Q.expiration - Q.date).dt.days * 7   # per 7 days, % of spot
    Q['wd'] = Q.expiration.dt.weekday.map(dict(enumerate(WD)))
    Q['new'] = False
    for a in ev:
        new_w = [w for w, d in first.items() if abs((d - a).days) <= 30]
        old_w = [w for w in WD if w in first and first[w] < a - pd.Timedelta(days=30) or w not in first and w in lst.iloc[0]]
        sess = vol.index
        i = sess.searchsorted(a)
        pre, post = sess[max(0, i - 60):i], sess[i + 20:i + 80]       # skip the first 4 weeks after listing
        vs = lambda s: vol.loc[s, [w for w in old_w if w in vol]].sum(axis=1).sum() / vol.loc[s].sum(axis=1).sum() * 100
        sp = lambda s, ws: Q[Q.date.isin(s) & Q.wd.isin(ws)].groupby('date').spr.median()
        out.append(f'  addition {a:%Y-%m-%d}: new {"".join(new_w)} | incumbent {"".join(old_w)} | incumbent volume share '
                   f'{vs(pre):.0f}% (60 sessions before) -> {vs(post):.0f}% (sessions 20-80 after)')
        a1, a2 = sp(pre, old_w), sp(post, old_w)
        out.append(f'    3% OTM 6-8 DTE put spread, incumbent expiries: median {a1.median():.1f}% -> {a2.median():.1f}% '
                   f'(p90 {a1.quantile(.9):.1f}% -> {a2.quantile(.9):.1f}%)')
        if new_w:
            b = sp(post, new_w)
            out.append(f'    same, new expiries after listing: median {b.median():.1f}% (p90 {b.quantile(.9):.1f}%), n days {len(b)}')
    # by expiry weekday over the last year and by period: does the 7-DTE contract cost more to trade on any weekday
    for lab, m in (('IS 2022-2023', Q.date.between('2022-01-01', '2023-12-31')), ('OOS 2024+', Q.date >= '2024-01-01')):
        t = Q[m].groupby('wd').agg(spr=('spr', 'median'), spr90=('spr', lambda s: s.quantile(.9)), prem=('prem', 'median'), n=('spr', 'size'))
        out.append(f'  {lab} 3% OTM 6-8 DTE puts by expiry weekday: ' +
                   ' | '.join(f'{w} spread {r.spr:.1f}% (p90 {r.spr90:.1f}) prem/7d {r.prem:.3f}% n {r.n}' for w, r in t.iterrows()))
    yr = vol[vol.index >= '2025-01-01']
    out.append('  2025+ volume share by expiry weekday (DTE <= 10): ' + ' '.join(f'{w} {v:.0f}%' for w, v in (yr.sum() / yr.sum().sum() * 100).items()))
print('\n'.join(out))

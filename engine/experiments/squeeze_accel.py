"""Are the squeeze signals an accelerant to our long techniques (logs 187-225 found no squeeze trade of their own)?
(a) Buyback authorization lead (buyback_authsize.md: authorization >= 5% of market cap, cap >= $1B, day-after open -> close 'oc',
    5-session 'y5'), split by short interest / shares, days to cover and the squeeze score on the filing day. A buyback is forced
    buying; on a crowded short it could set off covering.
(b) Live stack (QQQ put wheel): squeeze waves (squeeze_wave: most-shorted basket beat the universe by >= x over k sessions) as a
    timing signal. QQQ next open -> close h sessions later, and the worst low over the next 7 sessions (7d put risk).
IS 2020-23 (buyback: 2016-23), OOS 2024+. Median, mean ex-top 5%, win; never the mean alone.
  deck-stack exec backend -- timeout 1h python -u -W ignore -m engine.experiments.squeeze_accel"""
import numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_accel'

def st(r):
    r = r.dropna()
    if not len(r): return 'n    0'
    top = r.sort_values().iloc[:max(1, int(len(r) * .95))]
    return f'n {len(r):4d} median {r.median():+6.2%} mean ex-top5% {top.mean():+6.2%} win {(r > 0).mean():4.0%}'

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols = Q['idx'], Q['cols']; C = Q['C']
    out = []
    # (a) buyback lead
    B = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
    B = B[(B.sz >= .05) & (B.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
    sip = np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0).reindex(index=idx, columns=cols)
    dtc = np.exp(P['feats']['ldtc']).reindex(index=idx, columns=cols); sp = Q['SP'].reindex(index=idx, columns=cols)
    for k, f in (('si', sip), ('dtc', dtc), ('score', sp)):
        B[k] = [f.iat[i, cols.get_loc(t)] if t in cols and i >= 0 else np.nan
                for t, i in zip(B.ticker, idx.searchsorted(B.filed, 'right') - 1)]
    B['oos'] = B.filed >= F.IS_END
    out.append(f'(a) buyback lead: events {len(B)}, with short interest {B.si.notna().sum()}, si quantiles 50/90/99% '
               f'{B.si.quantile([.5, .9, .99]).round(3).tolist()}')
    for k in ('si', 'dtc', 'score'):
        cut = B.loc[~B.oos, k].quantile(2 / 3)
        for nm, m in ((f'{k} top third (>= {cut:.3g})', B[k] >= cut), (f'{k} rest', B[k] < cut), (f'{k} unknown', B[k].isna())):
            for y in ('oc', 'y5'):
                out.append(f'  {nm:28s} {y:2s} IS {st(B[y][m & ~B.oos])} | OOS {st(B[y][m & B.oos])}')
    for nm, m in (('si >= 10%', B.si >= .1), ('si >= 15%', B.si >= .15)):
        out.append(f'  {nm:28s} oc IS {st(B.oc[m & ~B.oos])} | OOS {st(B.oc[m & B.oos])}')
    # (b) squeeze waves as QQQ timing
    g = pd.concat([pd.read_parquet(p, columns=['ticker', 'open', 'low', 'close']).query('ticker == "QQQ"').assign(d=pd.Timestamp(p.stem))
                   for p in sorted(F.D.ROOT.joinpath('grouped').glob('*.parquet'))]).set_index('d').sort_index()
    R1 = C.pct_change(fill_method=None).where(~E.splits(C)).clip(-.9, 3)
    ok = (C >= 1) & (Q['DV20'] >= 1e6); top = sip.where(ok).rank(axis=1, pct=True) >= .9
    bk = R1.where(top.shift(1)).mean(axis=1).fillna(0); un = R1.where(ok.shift(1)).mean(axis=1).fillna(0)
    cb, cu = (1 + bk).cumprod(), (1 + un).cumprod()
    q = g.reindex(idx); q = q[q.index >= '2020-01-01']
    fw = {h: q.close.shift(-h) / q.open.shift(-1) - 1 for h in (1, 5, 20)}
    dd7 = pd.concat([q.low.shift(-s) for s in range(1, 8)], axis=1).min(1) / q.close - 1
    oos = q.index >= F.IS_END
    out.append(f'\n(b) squeeze waves -> QQQ (days {len(q)}); signal on day d, QQQ from the next open')
    for k, x in ((5, .05), (10, .05), (10, .1), (20, .1), (20, .15)):
        s = ((cb / cb.shift(k) - cu / cu.shift(k)) >= x).reindex(q.index).fillna(False)
        out.append(f'  basket beat universe >= {x:.0%} over {k} sessions: on {s.mean():.1%} of days')
        for nm, m in (('on ', s), ('off', ~s)):
            out.append(f'    {nm} ' + '  '.join(f'h{h} IS {fw[h][m & ~oos].median():+.2%} OOS {fw[h][m & oos].median():+.2%}' for h in (1, 5, 20))
                       + f'  7d low <= -3%: IS {(dd7[m & ~oos] <= -.03).mean():.0%} OOS {(dd7[m & oos] <= -.03).mean():.0%} (n {(m & ~oos).sum()}/{(m & oos).sum()})')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)

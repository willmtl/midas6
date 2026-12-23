# List 7 #6: parent after a spin-off. Shares first: does the parent's first post-separation move continue? Day 0 = the
# ex-date: the parent's most negative open gap vs prior close within 30 sessions of the child's first bar (which is often
# when-issued); events without a gap <= -1.5% are skipped. First move = parent day-0 open -> close, excess of SPY. Continuation = day-0 close -> +5/+10/+20
# sessions, excess of SPY, signed by the first move. Hand list of large US spin-offs 2020-2026 (parents with listed options).
#   deck-stack exec backend -- python -m engine.experiments.spinoff_parent
import numpy as np, pandas as pd
import engine.data as D
PAIRS = [('RTX', 'CARR'), ('RTX', 'OTIS'), ('MSGS', 'MSGE'), ('FTV', 'VNT'), ('SNX', 'CNXC'), ('MRK', 'OGN'), ('DTE', 'DTM'),
         ('XPO', 'GXO'), ('BBWI', 'VSCO'), ('IP', 'SLVM'), ('IBM', 'KD'), ('EXC', 'CEG'), ('ZBH', 'ZIMV'), ('BDX', 'EMBC'),
         ('ENOV', 'ESAB'), ('T', 'WBD'), ('XPO', 'RXO'), ('FBIN', 'MBC'), ('GE', 'GEHC'), ('LH', 'FTRE'), ('BWA', 'PHIN'),
         ('DHR', 'VLTO'), ('K', 'KLG'), ('NCR', 'NATL'), ('MMM', 'SOLV'), ('GE', 'GEV'), ('J', 'AMTM'), ('WDC', 'SNDK'),
         ('IAC', 'ANGI'), ('FTV', 'RAL'), ('HON', 'SOLS'), ('DD', 'Q')]
spy = D.bars('SPY').close; H = (5, 10, 20); rows, skip = [], []
for par, ch in PAIRS:
    try: c, p = D.bars(ch), D.bars(par)
    except Exception as e: skip.append(f'{par}/{ch}: {type(e).__name__}'); continue
    if c is None or p is None or not len(c) or not len(p): skip.append(f'{par}/{ch}: no bars'); continue
    d0 = c.index[0]
    if d0 < pd.Timestamp('2020-01-01') or d0 not in p.index: skip.append(f'{par}/{ch}: child first bar {d0.date()}'); continue
    pc = p.close; sx = spy.reindex(p.index); g0 = (p.open / pc.shift(1) - 1)[d0:].iloc[:30]
    d0 = g0.idxmin(); i = p.index.get_loc(d0); gap = g0.min()   # child's first bar is often when-issued: ex-date = parent's biggest open gap
    if gap > -0.015: skip.append(f'{par}/{ch}: no ex-date gap (min {gap:+.1%})'); continue
    m0 = p.close.iloc[i] / p.open.iloc[i] - 1 - (sx.iloc[i] / sx.iloc[i - 1] - 1)   # SPY close-close as the day-0 control
    r = dict(d0=d0, par=par, ch=ch, gap=gap, child_val=c.open.get(d0, np.nan) / pc.iloc[i - 1], m0=m0)
    for h in H:
        r[f'x{h}'] = (pc.iloc[i + h] / pc.iloc[i] - sx.iloc[i + h] / sx.iloc[i]) if i + h < len(pc) else np.nan
    rows.append(r)
R = pd.DataFrame(rows).sort_values('d0'); sg = np.sign(R.m0)
out = [f'events {len(R)}; skipped {len(skip)}: ' + '; '.join(skip),
       'day 0 = ex-date (parent biggest open gap after child first bar); gap = parent open/prior close; child_val = child open / parent prior close (ratio-free check);',
       'm0 = parent day-0 open->close minus SPY day 0; x5/x10/x20 = parent close-close excess of SPY after day 0\n']
out.append(R.to_string(index=False, formatters={k: '{:+.1%}'.format for k in ('gap', 'child_val', 'm0', 'x5', 'x10', 'x20')}))
for lab, m in (('IS 2020-23', R.d0.dt.year <= 2023), ('OOS 2024+', R.d0.dt.year >= 2024), ('all', R.d0.notna())):
    g = R[m]; s = sg[m]
    for h in H:
        v = (g[f'x{h}'] * s).dropna()   # + = continuation of the first move
        out.append(f'{lab:10s} +{h:2d}: n {len(v)} signed median {v.median():+.2%} continue {(v > 0).mean():.0%} p10 {v.quantile(.1):+.1%} p90 {v.quantile(.9):+.1%} '
                   f'| drop best 2: median {v.drop(v.nlargest(2).index).median():+.2%} | m0<0 n {(s < 0).sum()} raw x median {g[f"x{h}"].median():+.2%}')
print('\n'.join(out)); open('engine/reports/spinoff_parent.txt', 'w').write('\n'.join(out) + '\n')

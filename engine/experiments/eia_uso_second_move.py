# USO's second move after the EIA weekly petroleum report (Wed 10:30 ET; Thu when Mon-Wed has a market holiday).
# First reaction 10:25 close -> 10:55 close; second move from the 10:55 close (11:00 entry) to the 15:55 bar close and to
# the next session close. Signal: crude (WCESTUS1) and gasoline + distillate (WGTSTUS1 + WDISTUS1) weekly changes with
# the same sign (both draws = bullish). Placebo: the same 11:00 -> close move on every other session.
# Inventories: EIA API v2 (DEMO_KEY), cached in engine/.cache/eia/. Bars: Polygon 5m (2017+).
# Output: engine/reports/eia_uso_second_move.txt
import sys, json, urllib.request, numpy as np, pandas as pd
import engine.data as D
SER = ('WCESTUS1', 'WGTSTUS1', 'WDISTUS1')
def eia(s):
    def build():
        u = f'https://api.eia.gov/v2/seriesid/PET.{s}.W?api_key=DEMO_KEY&length=5000'
        d = json.load(urllib.request.urlopen(u, timeout=60))['response']['data']
        return pd.DataFrame({'period': pd.to_datetime([r['period'] for r in d]), 'v': [float(r['value']) for r in d]})
    return D._cached(f'eia/{s}_{D._today():%Y%m}', build).set_index('period').v.sort_index()
I = pd.concat({s: eia(s).diff() for s in SER}, axis=1).dropna()
I = I[I.index >= '2016-12-20']
CAL = D.bars('SPY', '2017-01-01').index
def release_day(p):   # p = week-ending Friday
    wed = p + pd.Timedelta(days=5); mon = p + pd.Timedelta(days=3)
    held = CAL[(CAL >= mon) & (CAL <= wed)]
    return wed if len(held) == 3 else p + pd.Timedelta(days=6)
def at(b, hm):   # close of the 5m bar starting at hm
    x = b[b.index.strftime('%H:%M') == hm]
    return x.close.iloc[0] if len(x) else np.nan
def day_moves(d, nxt):
    b = D.bars_5m('USO', str(d.date()))
    if len(b) < 70: return None
    p0, p1, pc = at(b, '10:25'), at(b, '10:55'), b.close.iloc[-1]
    bn = D.bars_5m('USO', str(nxt.date())) if nxt is not None else None
    pn = bn.close.iloc[-1] if bn is not None and len(bn) else np.nan
    return p1 / p0 - 1, pc / p1 - 1, pn / p1 - 1
rows = []
for p, x in I.iterrows():
    d = release_day(p)
    if d not in CAL or d >= pd.Timestamp(D._today()): continue
    k = CAL.get_loc(d); nxt = CAL[k + 1] if k + 1 < len(CAL) else None
    try: m = day_moves(d, nxt)
    except Exception as e: print('skip', d.date(), e, file=sys.stderr); continue
    if m is None: continue
    prod = x.WGTSTUS1 + x.WDISTUS1
    rows.append(dict(d=d, crude=x.WCESTUS1, prod=prod, r1=m[0], r2=m[1], r2n=m[2],
                     sig=-np.sign(x.WCESTUS1) if np.sign(x.WCESTUS1) == np.sign(prod) else 0))
R = pd.DataFrame(rows).dropna(subset=['r1', 'r2']); R['oos'] = R.d >= '2024-01-01'
# placebo: 11:00 -> close and 10:25 -> 10:55 on non-release sessions (sample 1 in 3 to bound Polygon calls)
rel = set(R.d)
P = []
for d in CAL[(CAL >= '2017-01-03') & (CAL < pd.Timestamp(D._today()))][::3]:
    if d in rel: continue
    try:
        b = D.bars_5m('USO', str(d.date()))
        if len(b) < 70: continue
        p0, p1 = at(b, '10:25'), at(b, '10:55'); P.append(dict(d=d, r1=p1 / p0 - 1, r2=b.close.iloc[-1] / p1 - 1))
    except Exception: pass
P = pd.DataFrame(P).dropna(); P['oos'] = P.d >= '2024-01-01'
R.to_csv('engine/reports/eia_uso_second_move_rows.csv', index=False)
bp = lambda v: v * 1e4
def line(name, v, oos):
    v = bp(v.dropna()); oos = oos.loc[v.index]
    if len(v) < 5: return f'{name:44s} n {len(v)}'
    t = v.mean() / v.std() * np.sqrt(len(v)); top = v.abs().nlargest(max(1, len(v) // 20)).index
    vx = v.drop(top)
    return (f'{name:44s} n {len(v):4d} mean {v.mean():+6.1f}bp med {v.median():+6.1f} t {t:+5.2f} hit {(v > 0).mean():.0%} | '
            f'IS {v[~oos].mean():+6.1f} (n{(~oos).sum()}) OOS {v[oos].mean():+6.1f} (n{oos.sum()}) | ex-top5%|x| {vx.mean():+6.1f} t {vx.mean() / vx.std() * np.sqrt(len(vx)):+5.2f}')
out = [f'EIA release days {len(R)} ({R.d.min().date()}..{R.d.max().date()}), aligned {int((R.sig != 0).sum())} (bull {int((R.sig > 0).sum())}, bear {int((R.sig < 0).sum())}); placebo sessions {len(P)}',
       'signed returns in bp; sig = +1 both draws, -1 both builds', '']
A = R[R.sig != 0]
out += ['== does the inventory signal predict the move?',
        line('first move 10:25->10:55 x sig (aligned)', A.r1 * A.sig, A.oos),
        line('second move 11:00->close x sig (aligned)', A.r2 * A.sig, A.oos),
        line('second move 11:00->next close x sig', A.r2n * A.sig, A.oos),
        '', '== continuation of the first reaction',
        line('11:00->close x sign(first move), all', R.r2 * np.sign(R.r1), R.oos),
        line('  aligned and first move agrees with sig', (A.r2 * A.sig)[np.sign(A.r1) == A.sig], A.oos),
        line('  aligned, first move disagrees', (A.r2 * A.sig)[np.sign(A.r1) != A.sig], A.oos),
        line('  big first move (|r1| top quartile, all)', (R.r2 * np.sign(R.r1))[R.r1.abs() >= R.r1.abs().quantile(.75)], R.oos),
        line('  next close x sign(first move), all', R.r2n * np.sign(R.r1), R.oos),
        line('placebo: other sessions 11:00->close x sign(10:25->10:55)', P.r2 * np.sign(P.r1), P.oos),
        line('placebo big first move', (P.r2 * np.sign(P.r1))[P.r1.abs() >= P.r1.abs().quantile(.75)], P.oos),
        '', f'first-move size: release median |r1| {bp(R.r1.abs().median()):.1f}bp vs placebo {bp(P.r1.abs().median()):.1f}bp']
print('\n'.join(out)); open('engine/reports/eia_uso_second_move.txt', 'w').write('\n'.join(out) + '\n')

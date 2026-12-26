"""New idea 12 (engine/reports/new_ideas_2026-12-26.md): TQQQ cash-secured put at matched tail risk, 2026-12-26.
Each Friday: the QQQ 0.20-delta put nearest 7 DTE vs a TQQQ 0.10-delta put (same expiry rule), both sold at the bid.
TQQQ size per QQQ put: n TQQQ shares so the TQQQ put's loss at a -30% TQQQ move (= QQQ -10% x 3) equals the QQQ put's
loss at QQQ -10% (net of credits). Return per week = n x TQQQ put P&L / QQQ strike (same capital as the QQQ put).
QQQ quotes: chain_1550 (15:50) and chain_eod (16:15, same time as TQQQ); TQQQ: chain_eod only (16:15, no 15:50 cached).
Settled on the 16:00 expiry close in entry-day shares (split factor). Idle days earn 0.
Also: TQQQ 0.20-delta at the same matching; credit per unit of -10% tail."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
QA = chain('QQQ', rights='P', dmax=12, lo=.75, hi=1.02)
QA = QA[(QA.bid > .01) & (QA.date.dt.weekday == 4)]
QE = chain('QQQ', 'chain_eod', rights='P', dmax=12, lo=.75, hi=1.02, wd=[4]); QE = QE[QE.bid > .01]
TE = chain('TQQQ', 'chain_eod', rights='P', dmax=12, lo=.4, hi=1.05, wd=[4]); TE = TE[TE.bid > .01]
QA, QE, TE = byday(QA), byday(QE), byday(TE)
fri = pd.DatetimeIndex(sorted(set(QA) & set(TE)))
say(f'Fridays with QQQ 15:50 and TQQQ EOD chains: {len(fri)} ({fri[0].date()} .. {fri[-1].date()})')
rows = []
for d in fri:
    e = nearest_exp(TE[d], d, 7, 5, 9)
    if e is None: continue
    r = dict(d=d)
    for nm, Qx, tk, dl in (('qa', QA, 'QQQ', .2), ('qe', QE, 'QQQ', .2), ('t10', TE, 'TQQQ', .1), ('t20', TE, 'TQQQ', .2)):
        if d not in Qx: break
        x = by_delta(Qx[d], e, 'P', dl, .01)
        ST = settle(tk, d, e)
        if x is None or np.isnan(ST): break
        K, S, b = x.name, x.S, x.bid
        shock = .9 if tk == 'QQQ' else .7
        r.update({f'{nm}_K': K, f'{nm}_b': b, f'{nm}_pl': b - max(K - ST, 0), f'{nm}_tail': max(K - shock * S, 0) - b, f'{nm}_S': S,
                  f'{nm}_mv': ST / S - 1})
    else:
        rows.append(r)
X = pd.DataFrame(rows).set_index('d')
say(f'weeks with all four puts: {len(X)}')
for q in ('qa', 'qe'):
    say(f'== vs QQQ put quoted at {"15:50" if q == "qa" else "16:15 EOD"}')
    base = X[f'{q}_pl'] / X[f'{q}_K']
    show(f'QQQ 0.20d put ({q})', base)
    for t in ('t10', 't20'):
        n = (X[f'{q}_tail'] / X[f'{t}_tail']).where(X[f'{t}_tail'] > 0)   # TQQQ shares per QQQ share
        r = n * X[f'{t}_pl'] / X[f'{q}_K']
        show(f'TQQQ {t[1:]}-delta put, tail-matched', r,
             f" | TQQQ notional / QQQ strike median {(n * X[f'{t}_K'] / X[f'{q}_K']).median():.2f}")
        say(f"    credit per unit -10% tail: QQQ median {(X[f'{q}_b'] / X[f'{q}_tail']).median():.3f}, TQQQ {(X[f'{t}_b'] / X[f'{t}_tail']).median():.3f}"
            f" | credit / capital: QQQ median {(X[f'{q}_b'] / X[f'{q}_K']).median() * 1e4:.1f} bp, TQQQ {(n * X[f'{t}_b'] / X[f'{q}_K']).median() * 1e4:.1f} bp")
        for nm, sl in (('2022', slice('2022', '2022')), ('2025-03..05', slice('2025-03', '2025-05')), ('2020-02..04', slice('2020-02', '2020-04'))):
            say(f"    {nm}: QQQ put sum {base[sl].sum() * 100:6.2f}% worst {base[sl].min() * 100:6.2f} | TQQQ sum {r[sl].sum() * 100:6.2f}% worst {r[sl].min() * 100:6.2f}")
        dn = X[f'{q}_mv'] < -.03
        say(f"    QQQ down >3% weeks (n {dn.sum()}): QQQ put mean {base[dn].mean() * 100:5.2f}% worst {base[dn].min() * 100:6.2f} | TQQQ mean {r[dn].mean() * 100:5.2f}% worst {r[dn].min() * 100:6.2f}")
# gate: only when TQQQ IV/3 exceeds QQQ IV by more than its IS median (TQQQ rich)
rich = X.index.map(lambda d: TE[d].iv.median()) / 3 / X.index.map(lambda d: QA[d].iv.median())
rich = pd.Series(rich, X.index); thr = rich[:'2023'].median()
n = X.qa_tail / X.t10_tail; r = n * X.t10_pl / X.qa_K; base = X.qa_pl / X.qa_K
say(f'== gate: TQQQ 0.10d when (TQQQ IV / 3) / QQQ IV > IS median {thr:.3f}, else QQQ 0.20d (15:50)')
show('gated swap', r.where(rich > thr, base))
show('QQQ 0.20d put (15:50) again', base)
save('ideas100b_12_tqqq', 'New idea 12: TQQQ cash-secured put at matched tail risk (2026-12-26)', 'VERDICT')

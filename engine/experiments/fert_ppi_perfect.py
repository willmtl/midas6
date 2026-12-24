# Perfecting the fertilizer-after-PPI lead (engine/reports/ntr_ppi.md, List 12 #101). Signal = k-month change in log
# nitrogen fertilizer PPI (FRED PCU325311325311): past-only terciles over 60 months (long top / short bottom) or its sign.
# Entry at the close of the first session on/after the 20th of the month after the PPI month (PPI is out ~mid-month);
# held 10 sessions or until the next monthly entry. Instruments NTR, CF, MOS, equal-weight basket (NTR+CF+MOS, CF+MOS
# before NTR lists in 2018), raw or minus SPY. Costs: 10 bp a side on the stock, 2 bp on the SPY hedge; a short pays a
# 3%/yr dividend carry (bars are not dividend-adjusted). Variants picked on IS 2020-23 Sharpe only; OOS 2024+ untouched;
# 2008-19 is a second, older out-of-sample (the rule was found on 2018+ data). Then the chosen rule on the live stack
# ("A+3D take 4x, wait", engine/.cache/stack_equity.csv) at 5/10/20%.
# Usage: python -m engine.experiments.fert_ppi_perfect   Output: stdout, saved as engine/reports/fert_ppi_perfect.txt
import itertools, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l12c.common import px, terc
ppi = np.log(D.fred('PCU325311325311').resample('MS').last())
P = px('NTR', 'CF', 'MOS', 'SPY')
R = P.pct_change()
R['FERT'] = R[['NTR', 'CF', 'MOS']].mean(1)                     # names as they list
idx = R.index
def entry(m):   # first session on/after the 20th of the month after PPI month m
    j = idx.searchsorted(m + pd.DateOffset(months=1, days=19)); return j if j < len(idx) else None
def book(k, kind, hold, side, inst, hedge):
    ch = ppi.diff(k).dropna()
    s = terc(ch, 60) if kind == 'terc' else np.sign(ch)
    if side == 'short': s = s.clip(upper=0)
    if side == 'long': s = s.clip(lower=0)
    pos = pd.Series(0.0, idx); trades = []
    ents = [(entry(m), v) for m, v in s.dropna().items() if entry(m) is not None]
    for n, (j, v) in enumerate(ents):
        end = min(j + hold, len(idx) - 1) if hold else (ents[n + 1][0] if n + 1 < len(ents) else len(idx) - 1)
        pos.iloc[j + 1:end + 1] = v                              # earn from the day after the entry close
        if v: trades.append((idx[j], v, end))
    x = R[inst] - (R.SPY if hedge else 0)
    pos[x.isna()] = 0
    r = (pos * x.fillna(0) - pos.diff().abs().fillna(0) * (10 + 2 * hedge) / 1e4 - (pos < 0) * .03 / 252)
    t = pd.Series({d: (1 + r.iloc[idx.get_loc(d) + 1:e + 1]).prod() - 1 for d, v, e in trades}, dtype=float)
    return r, t
def stats(r):
    if r.std() == 0 or len(r) < 20: return np.nan, np.nan, np.nan
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    return eq.iloc[-1] ** (1 / yrs) - 1, r.mean() / r.std() * 252 ** .5, (eq / eq.cummax() - 1).min()
PER = (('2008-19', '2008', '2019-12-31'), ('IS 2020-23', '2020', '2023-12-31'), ('OOS 2024+', '2024', '2100'))
def ttails(t):
    if len(t) == 0: return 'no trades'
    top = t.nlargest(max(1, len(t) // 10))
    return (f'n {len(t):3d} sum {t.sum() * 100:+6.1f}pt ex-top5 {t.drop(t.nlargest(5).index).sum() * 100:+6.1f} '
            f'ex-top10% {t.drop(top.index).sum() * 100:+6.1f} med {t.median():+.2%} win {(t > 0).mean():.0%}')
rows = []
GRID = list(itertools.product((1, 3, 6), ('terc', 'sign'), (10, 0), ('both', 'short', 'long'), ('NTR', 'CF', 'MOS', 'FERT'), (0, 1)))
for g in GRID:
    r, t = book(*g)
    row = dict(zip('k kind hold side inst hedge'.split(), g))
    for lab, a, b in PER:
        c, s, dd = stats(r[a:b]); row[lab] = s
    rows.append(row)
G = pd.DataFrame(rows)
lab = lambda g: f"k{g['k']} {g['kind']} {'hold10' if g['hold'] else 'month'} {g['side']} {g['inst']}{' -SPY' if g['hedge'] else ''}"
out = [f'Fertilizer after PPI: {len(G)} variants, Sharpe of the daily 1x book by period (picked on IS only)',
       f"OOS Sharpe > 0 in {(G['OOS 2024+'] > 0).mean():.0%} of variants; among the IS top 20: {(G.nlargest(20, 'IS 2020-23')['OOS 2024+'] > 0).mean():.0%}; "
       f"2008-19 > 0 among the IS top 20: {(G.nlargest(20, 'IS 2020-23')['2008-19'] > 0).mean():.0%}",
       'IS top 20:']
for _, g in G.nlargest(20, 'IS 2020-23').iterrows():
    out.append(f"  {lab(g):38s} 2008-19 {g['2008-19']:+.2f}  IS {g['IS 2020-23']:+.2f}  OOS {g['OOS 2024+']:+.2f}")
out.append('Mean Sharpe by one dimension (IS | OOS | 2008-19), to see plateaus:')
for dim in ('k', 'kind', 'hold', 'side', 'inst', 'hedge'):
    m = G.groupby(dim)[['IS 2020-23', 'OOS 2024+', '2008-19']].median()
    out.append(f'  {dim:5s} ' + '  '.join(f'{v}: {a:+.2f}|{b:+.2f}|{c:+.2f}' for v, (a, b, c) in m.iterrows()))
# detail for the original rule and the IS winners per side
picks = {'original (k3 terc month both NTR)': (3, 'terc', 0, 'both', 'NTR', 0)}
for sd in ('both', 'short', 'long'):
    g = G[G.side == sd].nlargest(1, 'IS 2020-23').iloc[0]
    picks[f'IS best {sd}'] = tuple(g[['k', 'kind', 'hold', 'side', 'inst', 'hedge']])
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
for name, g in picks.items():
    r, t = book(*g)
    out.append(f'== {name}: {lab(dict(zip("k kind hold side inst hedge".split(), g)))}')
    for lb, a, b in PER:
        c, s, dd = stats(r[a:b]); out.append(f'   {lb:10s} {c:+.1%} / {s:+.2f} / {dd:+.1%}   trades {ttails(t[a:b])}')
    sr = r.reindex(stack.index).fillna(0)
    for w in (0, .05, .1, .2):
        m = stack + w * sr
        out.append(f'   stack + {w:.2f}: ' + '  '.join(f'{lb} {"%+.1f / %.2f / %+.1f" % tuple(np.array(stats(m[a:b])) * (100, 1, 100))}'
                                                 for lb, a, b in (('all', '2020', '2100'),) + PER[1:]))
print('\n'.join(out))   # stdout saved as engine/reports/fert_ppi_perfect.txt

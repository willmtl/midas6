# Bond-market holidays (SIFMA full close, NYSE open: Columbus Day, Veterans Day) vs matched ordinary days.
# On each day: the nearest-expiry ATM straddle at 15:50 (chain_1550 mid) -> implied move per session
# (straddle/spot / sqrt(sessions to expiry) x sqrt(pi/2)); realized = next session's |close-to-close return|.
# Also the 7d ~3% OTM put (the wheel's strike area) price / spot. Matched days: same weekday 1-4 weeks before and after.
# Output: stdout (saved as engine/reports/bond_holiday_options.txt)
import glob, numpy as np, pandas as pd

def load(kind, tk, y):
    fs = sorted(f for f in glob.glob(f'engine/.cache/{kind}/{tk}/{y}*.parquet') if 'dte' not in f)
    return pd.read_parquet(fs[-1]) if fs else None

def closes(tk):
    f = max(glob.glob(f'engine/.cache/bars/{tk}_2019-01-01_*.parquet') or glob.glob(f'engine/.cache/bars/{tk}_*.parquet'),
            key=lambda f: f.rsplit('_', 1)[1])
    return pd.read_parquet(f)['close']

HOL = pd.to_datetime(['2020-10-12', '2020-11-11', '2021-10-11', '2021-11-11', '2022-10-10', '2022-11-11', '2023-10-09',
                      '2023-11-10', '2024-10-14', '2024-11-11', '2025-10-13', '2025-11-11', '2026-10-12', '2026-11-11'])
out = []
for tk in ('QQQ', 'SPY'):
    c = closes(tk)
    sess = c.index
    ch = pd.concat([load('chain_1550', tk, y) for y in range(2020, 2027)], ignore_index=True)
    ch = ch[(ch.bid > 0) & (ch.ask > ch.bid)]
    ch['mid'] = (ch.bid + ch.ask) / 2
    g = dict(tuple(ch.groupby('date')))
    rows = []
    for h in HOL:
        if h not in sess:
            continue
        i = sess.get_loc(h)
        cands = [sess[i + k] for k in (-20, -15, -10, -5, 5, 10, 15, 20) if 0 <= i + k < len(sess) - 1]
        for d in [h] + [x for x in cands if x not in HOL and x.weekday() == h.weekday()]:
            j = sess.get_loc(d)
            if j + 1 >= len(sess) or d not in g:
                continue
            q, s = g[d], c.iloc[j]
            e = q[q.expiration > d].expiration.min()
            n = ((sess > d) & (sess <= e)).sum()
            a = q[q.expiration == e]
            k = a.strike.iloc[(a.strike - s).abs().argmin()]
            st = a[a.strike == k].mid.sum() if len(a[a.strike == k]) == 2 else np.nan
            p7 = q[(q.right == 'P') & ((q.expiration - d).dt.days.between(6, 8))]
            p7 = p7.iloc[(p7.strike - s * 0.97).abs().argmin()] if len(p7) else None
            rows.append(dict(hol=h, day=d, is_h=d == h, n=n, imp=st / s / np.sqrt(n) * np.sqrt(np.pi / 2) * 100,
                             real=abs(c.iloc[j + 1] / s - 1) * 100,
                             put7=p7.mid / s * 100 if p7 is not None else np.nan,
                             spr7=(p7.ask - p7.bid) / p7.mid * 100 if p7 is not None else np.nan))
    R = pd.DataFrame(rows).dropna(subset=['imp'])
    R['ratio'] = R.real / R.imp
    H, M = R[R.is_h].set_index('hol'), R[~R.is_h].groupby('hol')[['imp', 'real', 'ratio', 'put7', 'spr7']].median()
    T = H[['imp', 'real', 'ratio', 'put7', 'spr7']].join(M, rsuffix='_m')
    T['imp_gap'] = T.imp - T.imp_m
    out.append(f'== {tk}: holiday vs median of matched same-weekday days (implied/realized next-session move, % of spot)')
    out.append(T.round(3).to_string())
    for lab, m in (('IS <2024', T.index < '2024-01-01'), ('OOS 2024+', T.index >= '2024-01-01')):
        t = T[m]
        out.append(f'{lab}: n {len(t)} | implied gap median {t.imp_gap.median():+.3f} pt (holiday higher {int((t.imp_gap > 0).sum())}/{len(t)}) | '
                   f'realized/implied holiday median {t.ratio.median():.2f} vs matched {t.ratio_m.median():.2f} | '
                   f'7d 3% OTM put {t.put7.median():.3f} vs {t.put7_m.median():.3f} | spread {t.spr7.median():.1f}% vs {t.spr7_m.median():.1f}%')
    out.append(f'biggest realized holiday next-session moves: {T.real.nlargest(3).round(2).to_dict()}')
print('\n'.join(out))

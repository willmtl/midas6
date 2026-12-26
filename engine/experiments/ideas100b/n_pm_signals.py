"""Polymarket odds as market signals (2026-12-26): 12-26 #79 recession odds +10 pts in 20 days -> smaller stack, #80
election odds swings -> sector ETFs, #83 tariff odds jumps -> stack gate (proxy for skipping new calendars), #85
prediction-market uncertainty index -> stack size, 12-25 #91 Polymarket Fed-decision odds vs the rates market -> TLT.
Odds: 12-hour price points (pmh.py); a day's value = the 12:00 UTC point (before the US open), applied with pv() (one more
session lag), so every trade starts at the close after the signal day. Polymarket history covers 2024-2026 only (IS
2020-23 is empty), so event studies split H1 (to 2025-06) / H2 (2025-07+); stack gates still print the house rows.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/n_pm_signals.py"""
import sys, re
sys.path.insert(0, 'engine/experiments/ideas100b')
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
from pmh import load
w0 = main()
M, PX = load()
P12 = PX[PX.ts.dt.hour == 12].copy(); P12['d'] = P12.ts.dt.tz_convert(None).dt.normalize()
P12 = P12.drop_duplicates(['token', 'd'], keep='last')
H2 = ix >= '2025-07-01'
def daily(q):
    t = M[M.question == q].tok.iloc[0]; s = P12[P12.token == t].set_index('d').p; return s
def halves(lbl, flag, rs, hs=(1, 5)):
    """flag on ix (already lagged); per stream next-h-day sum, on vs off, H1 / H2 (2024-01..2025-06 / 2025-07+)."""
    for nm, r in rs.items():
        for h in hs:
            y = r[::-1].rolling(h, min_periods=h).sum()[::-1]
            t = []
            for hn, m in (('H1', (ix >= '2024-01-01') & ~H2), ('H2', H2)):
                z = pd.DataFrame({'t': flag[m].astype(bool), 'y': y[m]}).dropna()
                t.append(f"{hn} " + ' | '.join(f"{'on ' if k else 'off'} n {len(g):3d} med {g.y.median()*1e4:6.1f} mean {g.y.mean()*1e4:6.1f} hit {(g.y > 0).mean():.0%}" for k, g in z.groupby('t')))
            print(f"  {lbl} {nm} next {h}d (bp): " + '  ||  '.join(t))

# ---- 12-26 #79 recession odds ----
print('\n#79 recession odds: active market = "U.S. Recession in 2024?" (from 2024-08), "U.S. recession before May 2025?" (from 2024-09-27), "US recession in 2025?" (from 2025-01-08); flag = active market +10 pts over 20 sessions')
rec = [daily('U.S. Recession in 2024?'), daily('U.S. recession before May 2025?'), daily('US recession in 2025?')]
rec[0] = rec[0][:'2024-09-26']; rec[1] = rec[1][:'2025-01-07']
ch20 = pd.concat([f(s).loc[s.index.min():s.index.max()].diff(20) for s in rec]).sort_index()
lvl = pd.concat([f(s).loc[s.index.min():s.index.max()] for s in rec]).sort_index()
ch20 = ch20[~ch20.index.duplicated()]; lvl = lvl[~lvl.index.duplicated()]
print(f"  level: min {lvl.min():.2f} max {lvl.max():.2f}; 20-session change p90 {ch20.quantile(.9):+.3f}")
fl = (ch20 >= .10).reindex(ix).fillna(False)
print('  episodes: ' + ', '.join(f"{e} (level {lvl.get(pd.Timestamp(e[:10]), np.nan):.2f})" for e in episodes(fl)))
for e in episodes(fl):
    d = pd.Timestamp(e[:10]); i = ix.get_indexer([d])[0]
    print(f"    {e}: next 20 sessions after the start: stack {G0.iloc[i+1:i+21].sum()*100:+.1f}%, QQQ {qq.iloc[i+1:i+21].sum()*100:+.1f}%")
g79 = pv(fl)
halves('#79 flag', g79, {'stack': G0, 'QQQ': qq}, (5, 20))
gate('#79 stack at 50% while recession odds are up 10 pts in 20 sessions', 1 - .5 * g79)

# ---- 12-26 #80 election odds swings -> sectors ----
print('\n#80 "Will Donald Trump win the 2024 US Presidential Election?" daily change (12:00 UTC); big = |change| >= 4 pts; '
      'Trump up -> XLE, KRE, IBIT; Trump down -> ICLN, TAN; excess over SPY from the next close (bp)')
tr = daily('Will Donald Trump win the 2024 US Presidential Election?')[:'2024-11-05']; dtr = tr.diff()
print(f"  daily change |p| quantiles 50/90/99: {dtr.abs().quantile(.5):.3f} {dtr.abs().quantile(.9):.3f} {dtr.abs().quantile(.99):.3f}; n days {dtr.notna().sum()}")
spy = px_r('SPY')
for tk, sgn in (('XLE', 1), ('KRE', 1), ('IBIT', 1), ('ICLN', -1), ('TAN', -1)):
    ex = px_r(tk) - spy
    s = pv(dtr.fillna(0)); s = s[(ix >= '2024-01-02') & (ix <= '2024-11-06')]
    for h in (1, 5):
        y = ex[::-1].rolling(h, min_periods=h).sum()[::-1].reindex(s.index)
        t = []
        for hn, m in (('Jan-Jun', s.index < '2024-07-01'), ('Jul-Nov', s.index >= '2024-07-01')):
            on = (sgn * s[m] >= .04); off = s[m].abs() < .04
            t.append(f"{hn}: favoured n {on.sum():2d} med {y[m][on].median()*1e4:6.1f} hit {(y[m][on] > 0).mean():.0%} | quiet med {y[m][off].median()*1e4:5.1f}")
        print(f"  {tk} next {h}d: " + '  ||  '.join(t))
    print(f"    {tk} corr(daily odds change, next-day excess) {s.corr(ex.reindex(s.index)):+.2f}; election-night (2024-11-06) excess {ex.get(pd.Timestamp('2024-11-06'), np.nan)*1e4:+.0f} bp")

# ---- 12-26 #83 tariff odds jumps ----
print('\n#83 tariff escalation day = an imposition-type market +15 pts or a relief-type market (lower / reduce / remove / agreement) -15 pts in a day')
tm = M[M.question.str.contains('tariff', case=False) & ~M.question.str.contains(r'\bsay\b|fart|dividend|generate|between|less than|greater than', case=False)].copy()
tm['sgn'] = np.where(tm.question.str.contains('lower|reduce|remove|agreement', case=False), -1, 1)
esc = pd.Series(0., ix); rel = pd.Series(0., ix)
for _, m in tm.iterrows():
    s = P12[P12.token == m.tok].set_index('d').p.diff() * m.sgn
    esc = esc.add((s >= .15).astype(float).reindex(ix).fillna(0), fill_value=0); rel = rel.add((s <= -.15).astype(float).reindex(ix).fillna(0), fill_value=0)
print(f"  {len(tm)} markets ({(tm.sgn > 0).sum()} imposition, {(tm.sgn < 0).sum()} relief); escalation days {int((esc > 0).sum())}: "
      + ', '.join(f'{d:%Y-%m-%d}' for d in esc[esc > 0].index))
print(f"  relief days {int((rel > 0).sum())}: " + ', '.join(f'{d:%Y-%m-%d}' for d in rel[rel > 0].index))
g83 = pv(esc > 0)
halves('#83 escalation', g83, {'stack': G0, 'QQQ': qq})
halves('#83 relief', pv(rel > 0), {'stack': G0, 'QQQ': qq})
for d in esc[esc > 0].index:
    i = ix.get_indexer([d])[0]; print(f"    escalation {d:%Y-%m-%d}: stack next 5 {G0.iloc[i+1:i+6].sum()*100:+.2f}%  QQQ next 5 {qq.iloc[i+1:i+6].sum()*100:+.2f}%")
gate('#83 stack off for 5 sessions after a tariff escalation day', 1 - hold(g83, 5))

# ---- 12-26 #85 prediction-market uncertainty index ----
print('\n#85 uncertainty index = mean |daily change| across politics / economy / other markets priced 5-95c both days, >= 3 days from the scheduled end; >= 20 markets a day')
mm = M[M.cat.isin(['politics', 'economy', 'other'])][['tok', 'end_date']].rename(columns={'tok': 'token'})
U = P12.merge(mm, on='token').sort_values(['token', 'd'])
U['p0'] = U.groupby('token').p.shift(); U['d0'] = U.groupby('token').d.shift()
U = U[((U.d - U.d0).dt.days == 1) & U.p.between(.05, .95) & U.p0.between(.05, .95) & ((U.end_date.dt.tz_convert(None) - U.d).dt.days >= 3)]
ui = U.assign(a=(U.p - U.p0).abs()).groupby('d').agg(a=('a', 'mean'), n=('a', 'size'))
ui = ui[ui.n >= 20].a; ui5 = ui.rolling(5, min_periods=3).mean()
print(f"  index days {len(ui)} ({ui.index.min():%Y-%m-%d}..{ui.index.max():%Y-%m-%d}); median {ui.median()*100:.2f} pts; 5-day mean used")
t85 = fwd('#85 uncertainty (5-day mean), trailing 120-day rank terciles', pv(ui5), roll=120)
halves('#85 top tercile', t85 == 2, {'stack': G0, 'QQQ': qq})
gate('#85 stack at 50% in the top uncertainty tercile', 1 - .5 * (t85 == 2).astype(float))

# ---- 12-25 #91 Fed odds vs rates ----
print('\n#91 Polymarket expected change at the next FOMC = sum(p_i x move_i) / sum(p_i) over the meeting\'s outcome markets;'
      ' rates market proxy = 3-month bill (FRED DTB3; no fed funds futures, no 2-year yield cached)')
fm = M[M.question.str.contains(r'Fed (?:decreases|increases) interest rates|No change in Fed', case=False)].copy()
def mv(q):
    q = q.lower()
    if 'no change' in q: return 0
    b = int(re.search(r'(\d+)\+? bps', q).group(1)); return -b if 'decrease' in q else b
fm['mv'] = fm.question.map(mv); fm['meet'] = fm.end_date.dt.tz_convert(None).dt.normalize()
X = P12.merge(fm[['tok', 'mv', 'meet']].rename(columns={'tok': 'token'}), on='token')
X = X[X.d < X.meet]
ex_ = X.groupby(['meet', 'd']).apply(lambda g: (g.p * g.mv).sum() / g.p.sum() if g.p.sum() > .5 else np.nan).dropna().reset_index(name='e')
ex_ = ex_.sort_values(['d', 'meet']).drop_duplicates('d')                  # next meeting only
ex_['de'] = ex_.groupby('meet').e.diff()
E = ex_.set_index('d'); de = E.de.dropna()
print(f"  days {len(E)} ({E.index.min():%Y-%m-%d}..{E.index.max():%Y-%m-%d}), meetings {E.meet.nunique()}; daily change |bp| p90 {de.abs().quantile(.9):.1f}")
b3 = fredc('DTB3', 0) * 100; db3 = b3.diff()
tlt = px_r('TLT')
for k in (-2, -1, 0, 1, 2):
    a = pd.concat([de, db3.shift(-k).reindex(de.index)], axis=1).dropna()
    t_ = pd.concat([de, tlt.shift(-k).reindex(de.index)], axis=1).dropna()
    print(f"  corr(Polymarket change on day t, bill-yield change on t{k:+d}) {a.corr().iloc[0, 1]:+.2f} (n {len(a)}) | TLT return on t{k:+d} {t_.corr().iloc[0, 1]:+.2f}")
dov = (de <= -5).reindex(ix).fillna(False); div = dov & (db3.reindex(ix).fillna(0) >= 0)
print(f"  dovish days (<= -5 bp) {int(dov.sum())}; of which bills not falling the same day {int(div.sum())}")
halves('#91 dovish shift -> TLT', pv(dov), {'TLT': tlt, 'QQQ': qq})
halves('#91 dovish, bills not yet moved -> TLT', pv(div), {'TLT': tlt})
haw = (de >= 5).reindex(ix).fillna(False)
halves('#91 hawkish shift (buy-only: stay out) TLT', pv(haw), {'TLT': tlt})

# List 7 #7: EWJ on US sessions when Tokyo is closed. EWJ's NAV is stale, so its price is the only Japan quote
# (CME Nikkei futures are not in our data, so fair value = a beta fit on normal days: EWJ ~ SPY + yen via FXY, trailing
# 250 sessions). Divergence = EWJ close-close return on the holiday session minus the fitted value. Tests, ETF first:
# (a) does the divergence revert next session (EWJ next close-close, signed by -divergence)? (b) when Tokyo reopens,
# does the Nikkei's open gap match EWJ's holiday-session move (does Tokyo catch up)? Tokyo closed = US session with no
# EODHD N225.INDX bar. IS 2016-23 vs OOS 2024+, tails split.
#   deck-stack exec backend -- python -m engine.experiments.ewj_tokyo_holiday
import numpy as np, pandas as pd
import engine.data as D
nk = D._cached('eodhd/N225_INDX', lambda: pd.DataFrame(D._eodhd('eod/N225.INDX', **{'from': '2015-01-01'})))
nk = nk.assign(date=pd.to_datetime(nk.date)).set_index('date')
e, s, y = (D.bars(t, '2015-01-01') for t in ('EWJ', 'SPY', 'FXY'))
r = pd.DataFrame({k: v.adj_close.pct_change() for k, v in (('ewj', e), ('spy', s), ('fxy', y))}).dropna()['2016':]
r = r[r.index <= nk.index[-1]]
closed = ~r.index.isin(nk.index)
fit = np.full(len(r), np.nan)
for i in np.where(closed)[0]:   # fair value from the prior 250 normal sessions only
    w = r.iloc[max(0, i - 400):i][~closed[max(0, i - 400):i]].iloc[-250:]
    b = np.linalg.lstsq(np.c_[np.ones(len(w)), w.spy, w.fxy], w.ewj, rcond=None)[0]
    fit[i] = b[0] + b[1] * r.spy.iloc[i] + b[2] * r.fxy.iloc[i]
r['div'] = r.ewj - fit; r['nxt'] = r.ewj.shift(-1); r['nxt2'] = r.ewj.shift(-1) + r.ewj.shift(-2)
nko = nk.open / nk.close.shift(1) - 1   # Tokyo reopen gap vs last Tokyo close
H = r[closed].copy()
H['tk_gap'] = [nko[nko.index > d].iloc[0] if (nko.index > d).any() else np.nan for d in H.index]
H['tk_d'] = [nko.index[nko.index > d][0] if (nko.index > d).any() else pd.NaT for d in H.index]
H['ewj_run'] = [r.ewj[(r.index > nk.index[nk.index < d][-1]) & (r.index < tkd)].sum() if pd.notna(tkd) else np.nan
                for d, tkd in zip(H.index, H.tk_d)]   # EWJ return over all US sessions Tokyo missed (incl. US-normal days before reopen)
out = [f'US sessions with Tokyo closed 2016+: {len(H)} (of {len(r)}); fair value fit on 250 prior normal sessions (const, SPY, FXY)']
def stat(lab, v):
    v = v.dropna(); t = v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan
    out.append(f'{lab:44s} n {len(v):3d} median {v.median()*1e4:+6.1f}bp hit {(v > 0).mean():.0%} p10 {v.quantile(.1)*1e4:+6.0f} p90 {v.quantile(.9)*1e4:+6.0f} t {t:+.2f}'
               f' | ex top/bottom 10%: median {v[(v > v.quantile(.1)) & (v < v.quantile(.9))].median()*1e4:+6.1f}bp')
big = H['div'].abs() >= H['div'].abs().quantile(0.5)
for lab, m in (('IS 2016-23', H.index.year <= 2023), ('OOS 2024+', H.index.year >= 2024)):
    g = H[m]; out.append(f'\n{lab}')
    stat('|divergence| (bp)', g['div'].abs())
    stat('next EWJ session x -sign(div) (+ = reverts)', g.nxt * -np.sign(g['div']))
    stat('next 2 sessions x -sign(div)', g.nxt2 * -np.sign(g['div']))
    stat('  big half |div|: next x -sign(div)', g.nxt[big[m]] * -np.sign(g['div'][big[m]]))
    stat('Tokyo reopen gap - EWJ run while closed', g.tk_gap - g.ewj_run)
    c = g[['tk_gap', 'ewj_run']].dropna(); out.append(f'  corr(Tokyo reopen gap, EWJ run) {c.tk_gap.corr(c.ewj_run):+.2f}, slope {np.polyfit(c.ewj_run, c.tk_gap, 1)[0]:+.2f}')
norm = r[~closed]; out.append(f'\ncontrol: normal days |EWJ - SPY/FXY fit| not computed; normal-day next-session x -sign(EWJ - SPY) median '
                              f'{(norm.nxt * -np.sign(norm.ewj - norm.spy)).median()*1e4:+.1f}bp')
out.append('\nbiggest |divergence| holiday sessions: date, div, next, Tokyo gap, EWJ run')
for d, x in H.reindex(H['div'].abs().nlargest(12).index).iterrows():
    out.append(f'  {d.date()} {x["div"]*1e4:+6.0f} {x.nxt*1e4:+6.0f} {x.tk_gap*1e4:+6.0f} {x.ewj_run*1e4:+6.0f}')
print('\n'.join(out)); open('engine/reports/ewj_tokyo_holiday.txt', 'w').write('\n'.join(out) + '\n')

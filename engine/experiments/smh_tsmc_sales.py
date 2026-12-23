# List 7 #2: SMH call spreads after TSMC monthly sales. Shares first. TSMC posts monthly revenue after the Taiwan close
# on or before the 10th (investor.tsmc.com is behind Cloudflare, so exact dates and figures are unavailable here):
# release day R = the last Taiwan session on or before the 10th (approximate). Surprise proxy = 2330.TW next Taiwan
# session close/close minus TAIEX. First executable US quote = the US open on that same date (after Taiwan's session),
# so the US trade is SMH - QQQ open->close and open->+5 sessions close, signed by the surprise. Control: every other
# US session's SMH - QQQ signed by the same-day 2330.TW - TAIEX move. IS 2016-23 vs OOS 2024+, tails split.
#   deck-stack exec backend -- python -m engine.experiments.smh_tsmc_sales
import numpy as np, pandas as pd
import engine.data as D
def eod(sym):
    return D._cached(f'eodhd/{sym}', lambda: pd.DataFrame(D._eodhd(f'eod/{sym}', **{'from': '2015-01-01'})))
def px(sym):
    x = eod(sym); x.index = pd.to_datetime(x.date); return x.adjusted_close.astype(float)
tw, tx = px('2330.TW'), px('TWII.INDX')
tw = tw.reindex(tx.index).ffill(); ex = tw.pct_change() - tx.pct_change()   # TSMC excess of TAIEX per Taiwan session
S, Qq = D.bars('SMH'), D.bars('QQQ'); us = S.index.intersection(Qq.index)
oc = (S.close / S.open - Qq.close / Qq.open).reindex(us)
o5 = (S.close.shift(-5) / S.open - Qq.close.shift(-5) / Qq.open).reindex(us)
rows = []
for m in pd.date_range('2016-01-01', '2026-12-01', freq='MS'):
    t = tx.index[tx.index <= m + pd.Timedelta(days=9)]
    if not len(t) or t[-1] < m: continue
    R = t[-1]; nx = tx.index[tx.index > R]
    if not len(nx): continue
    n = nx[0]; u = us[us >= n]
    if not len(u) or (u[0] - n).days > 4: continue
    rows.append(dict(R=R, tw=n, us=u[0], s=ex[n], oc=oc[u[0]], o5=o5[u[0]]))
E = pd.DataFrame(rows).dropna()
ctl = pd.DataFrame(dict(s=ex.reindex(us), oc=oc, o5=o5)).dropna(); ctl = ctl[~ctl.index.isin(E.us)]
out = [f'release months {len(E)} (approximate dates: last Taiwan session on/before the 10th); control US sessions {len(ctl)}']
def row(lab, s, v):
    v = (v * np.sign(s)).dropna()
    t = v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan
    trim = v[(v > v.quantile(.1)) & (v < v.quantile(.9))]
    out.append(f'{lab:44s} n {len(v):4d} median {v.median() * 1e4:+6.1f}bp hit {(v > 0).mean():.0%} p10 {v.quantile(.1) * 1e4:+5.0f} p90 {v.quantile(.9) * 1e4:+5.0f} '
               f't {t:+.2f} | trimmed 10/90 mean {trim.mean() * 1e4:+5.1f}bp')
for per, a, b in (('IS 2016-23', '2016', '2023'), ('OOS 2024+', '2024', '2026')):
    e = E[(E.us.dt.year >= int(a)) & (E.us.dt.year <= int(b))]; c = ctl[a:b]
    out.append(f'\n{per}')
    row('release: SMH-QQQ open->close x sign(TSMC xs)', e.s, e.oc); row('release: SMH-QQQ open->+5 close x sign', e.s, e.o5)
    big = e[e.s.abs() >= e.s.abs().median()]
    row('  big half |TSMC xs|: open->close', big.s, big.oc); row('  big half |TSMC xs|: open->+5', big.s, big.o5)
    row('control days: open->close x sign', c.s, c.oc); row('control days: open->+5 x sign', c.s, c.o5)
out.append('\nlargest |TSMC xs| release months: US date, TSMC xs, SMH-QQQ oc, o5')
for x in E.reindex(E.s.abs().sort_values(ascending=False).index).head(10).itertuples():
    out.append(f'  {x.us.date()} {x.s:+.1%} {x.oc:+.2%} {x.o5:+.2%}')
print('\n'.join(out)); open('engine/reports/smh_tsmc_sales.txt', 'w').write('\n'.join(out) + '\n')

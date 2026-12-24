# Recovery after a public short-seller report: wait for the stock to close above its first post-report session's high,
# then hold shares h sessions from that close. Events = Polygon news titles matching news_spike.KW2 'short seller'
# (activist names), article naming <= 2 tickers, 2021-06..2026-11; day 0 = the first session at/after the article
# (after 16:00 ET -> next session); one event per ticker per 30 sessions; day-0 close-to-close return <= -5% (the report hit).
# Trigger: first session 1..20 after day 0 whose close > day-0 high. Controls: same day 0, |day-0 return - event's| <= 2pp,
# close >= $5, day-0 dollar volume >= $5M, no short-seller title within 10 days; same trigger and hold; paired with the
# median control. Also the old style: fixed hold from the day-0 close. IS = 2021-23, OOS 2024+. Shares only (options
# only if the share effect holds IS and OOS and is not top-event driven).
# Output: engine/reports/short_report_recovery.txt
import numpy as np, pandas as pd
import concurrent.futures as cf
from engine.experiments.news_sent import month
from engine.experiments.gap_news import panel
from engine.experiments.news_spike import KW2

with cf.ThreadPoolExecutor(4) as ex:
    n = pd.concat(ex.map(month, [str(q) for q in pd.period_range('2021-06', '2026-11', freq='M')]))
n = n[n.ticker.str.fullmatch(r'[A-Z]{1,5}', na=False)]
ts = pd.to_datetime(n.t, utc=True).dt.tz_convert('America/New_York')
n['d'] = (ts.dt.normalize() + pd.to_timedelta((ts.dt.hour >= 16).astype(int), unit='D')).dt.tz_localize(None)
few = n.groupby(['t', 'title']).ticker.transform('size') <= 2
E = n[few & n.title.str.contains(KW2['short seller'], case=False, regex=True, na=False)][['d', 'ticker', 'title']]
SS = set(zip(n[n.title.str.contains(KW2['short seller'], case=False, regex=True, na=False)].ticker, n.d))

p = panel('2021-01-01')
O, H, C, V = (p.pivot(index='date', columns='ticker', values=c) for c in ('open', 'high', 'close', 'volume'))
cal = C.index
R0 = C.pct_change(fill_method=None); DV = C * V
Cv, Hv = C.values, H.values
col = {t: i for i, t in enumerate(C.columns)}
HOLD = (5, 10, 21)

def path(j, i0):
    """Trigger and returns for ticker column j with day 0 at row i0: (trigger offset, {h: ret from trigger close}, {h: ret from day-0 close})."""
    hi, k = Hv[i0, j], None
    for o in range(1, 21):
        if i0 + o < len(cal) and Cv[i0 + o, j] > hi: k = i0 + o; break
    fx = {h: Cv[i0 + h, j] / Cv[i0, j] - 1 for h in HOLD if i0 + h < len(cal)}
    tr = {h: Cv[k + h, j] / Cv[k, j] - 1 for h in HOLD if k is not None and k + h < len(cal)}
    return (None if k is None else k - i0), tr, fx

rows, last, rng = [], {}, np.random.default_rng(0)
for d, t in E.sort_values('d')[['d', 'ticker']].drop_duplicates().itertuples(index=False):
    if t not in col: continue
    i0 = cal.searchsorted(d)
    if i0 >= len(cal) - 1 or i0 < 1 or i0 - last.get(t, -99) < 30: continue
    last[t] = i0
    r0 = R0.iat[i0, col[t]]
    if not r0 <= -.05: continue
    k, tr, fx = path(col[t], i0)
    m = (R0.iloc[i0] - r0).abs() <= .02
    m &= (C.iloc[i0 - 1] >= 5) & (DV.iloc[i0] >= 5e6)
    cands = [c for c in m.index[m.fillna(False)] if c != t and not any((c, cal[i0] + pd.Timedelta(days=x)) in SS for x in range(-10, 11))]
    ctl = [path(col[c], i0) for c in rng.permutation(cands)[:30]]
    row = dict(d=cal[i0], t=t, r0=r0, k=k, ncand=len(cands), ctl_trig=np.mean([c[0] is not None for c in ctl]) if ctl else np.nan)
    for h in HOLD:
        row[f'tr{h}'] = tr.get(h, np.nan); row[f'fx{h}'] = fx.get(h, np.nan)
        row[f'ctr{h}'] = np.nanmedian([c[1].get(h, np.nan) for c in ctl if c[0] is not None]) if any(c[0] is not None for c in ctl) else np.nan
        row[f'cfx{h}'] = np.nanmedian([c[2].get(h, np.nan) for c in ctl]) if ctl else np.nan
    rows.append(row)
X = pd.DataFrame(rows)
X.to_csv('engine/reports/short_report_recovery_rows.csv', index=False)

def fmt(v):
    v = v.dropna()
    if not len(v): return 'n 0'
    top = v.nlargest(max(1, len(v) // 10))
    return f"n {len(v):3d} med {v.median() * 100:+6.2f} win {(v > 0).mean():4.0%} sum {v.sum() * 100:+7.1f} top10% {top.sum() * 100:+6.1f} ex-top {(v.sum() - top.sum()) * 100:+7.1f}"
out = [f"short-seller titles {len(E)}; events with day-0 <= -5%: {len(X)} (IS {(X.d < '2024').sum()}, OOS {(X.d >= '2024').sum()}); "
       f"day-0 median {X.r0.median():.1%}; triggered (close > day-0 high within 20 sessions) {X.k.notna().mean():.0%} vs controls {X.ctl_trig.mean():.0%}"]
for h in HOLD:
    out.append(f"\n== hold {h} sessions")
    for nm, v in ((f'trigger, report', X[f'tr{h}']), (f'trigger, report - median control', X[f'tr{h}'] - X[f'ctr{h}']),
                  (f'fixed from day 0, report', X[f'fx{h}']), (f'fixed from day 0, report - control', X[f'fx{h}'] - X[f'cfx{h}'])):
        out.append(f"{nm:36s} IS  {fmt(v[X.d < '2024'])}")
        out.append(f"{'':36s} OOS {fmt(v[X.d >= '2024'])}")
out.append("\ntop 5 trigger events (21 sessions): " + ', '.join(f"{r.t} {r.d.date()} {r.tr21:+.0%}" for r in X.nlargest(5, 'tr21').itertuples()))
print('\n'.join(out)); open('engine/reports/short_report_recovery.txt', 'w').write('\n'.join(out) + '\n')

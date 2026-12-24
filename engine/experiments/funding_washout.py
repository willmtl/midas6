# List 7 #3: IBIT call spreads after a perp funding washout. Shares/spot first: does BTC (and IBIT 2024+) rise after
# funding goes unusually negative and BTC stops making new lows? Events: 3-day Binance BTCUSDT funding sum < 0 and below
# its trailing 365-day 10th percentile within the last 10 days, then the first day with no new 20-day closing low for
# 3 days (20-day cooldown). Entry next day close (UTC daily), forward 5/10/20 days. Controls: every day; days the BTC
# trend rule (close > 50d mean) is on. IS 2020-23 vs OOS 2024+, tails split. Data: engine/.cache/crypto (stack_crypto_carry).
#   deck-stack exec backend -- python -m engine.experiments.funding_washout
import numpy as np, pandas as pd
import engine.data as D
f = pd.read_parquet('engine/.cache/crypto/funding_BTCUSDT.parquet').iloc[:, 0]
c = pd.read_parquet('engine/.cache/crypto/kl_spot_BTCUSDT.parquet').iloc[:, 0]
c.index = c.index.normalize(); f = f.reindex(c.index).fillna(0)
f3 = f.rolling(3).sum(); wash = (f3 < 0) & (f3 < f3.rolling(365, min_periods=180).quantile(0.10))
recent = wash.rolling(10, min_periods=1).max().astype(bool)
nolow = (c > c.rolling(20).min()).rolling(3).min().astype(bool)   # no new 20-day closing low on each of the last 3 days
sig = recent & nolow & (c.rolling(20).min() < c.rolling(60).min().shift(20).fillna(np.inf))   # some fresh low was made in the window
ev, last = [], None
for d in sig[sig].index:
    if d.year >= 2020 and (last is None or (d - last).days >= 20): ev.append(d); last = d
H = (5, 10, 20)
fw = {h: c.shift(-1 - h) / c.shift(-1) - 1 for h in H}
trend = c > c.rolling(50).mean()
out = [f'events {len(ev)} (washout days {int(wash["2020":].sum())})']
def row(lab, idx):
    s = []
    for h in H:
        v = fw[h].reindex(idx).dropna()
        if not len(v): s.append(f'{h}d n0'); continue
        top = v.nlargest(max(1, len(v) // 10)).sum() / v[v > 0].sum() if (v > 0).any() else np.nan
        s.append(f'{h}d n{len(v)} med {v.median():+.1%} hit {(v > 0).mean():.0%} p10 {v.quantile(.1):+.1%} p90 {v.quantile(.9):+.1%} top10%share {top:.0%}')
    out.append(f'{lab:28s} ' + ' | '.join(s))
for per, a, b in (('IS 2020-23', '2020', '2023'), ('OOS 2024+', '2024', '2026')):
    E = [d for d in ev if a <= str(d.year) <= b]; days = c[a:b].index
    out.append(f'\n{per}')
    row('washout events', E); row('all days', days); row('trend on days', days[trend[days]]); row('trend off days', days[~trend[days]])
    row('events with trend on', [d for d in E if trend[d]])
out.append('\nevent list: date, 3d funding (bp), fwd 5/10/20d BTC, trend on, IBIT fwd 5/10/20 sessions')
ib = D.bars('IBIT').close['2024-01-11':]   # vendor history before the Jan 2024 launch is another listing
for d in ev:
    j = ib.index.searchsorted(d + pd.Timedelta(days=1))   # first US close after the UTC daily close
    ibr = ' '.join(f'{ib.iloc[j + h] / ib.iloc[j] - 1:+.1%}' if j + h < len(ib) and d >= ib.index[0] else '  na' for h in H)
    out.append(f'  {d.date()} {f3[recent[:d].index][-10:].min() * 1e4:+6.1f} ' + ' '.join(f'{fw[h][d]:+.1%}' for h in H) + f' {"T" if trend[d] else "-"} | {ibr}')
print('\n'.join(out)); open('engine/reports/funding_washout.txt', 'w').write('\n'.join(out) + '\n')

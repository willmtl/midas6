# Weekend IBIT put spread for BTC trend exposure. Underlying first: BTC 20d trend sleeve (long when BTC > BTC 20 days ago,
# as in swing_wheel/stack_mix_mr_btc.py) held through the weekend as IBIT: Friday close -> Monday close of BTC-USD daily
# (yfinance UTC days; Fri..Mon = Sat+Sun+Mon returns). Is the weekend left tail worse than a same-length weekday window?
# Payoff of a 5%/10% OTM put spread at intrinsic vs the premium needed to break even.
# Output: engine/reports/btc_weekend_hedge.txt
import numpy as np, pandas as pd, yfinance as yf
btc = yf.download('BTC-USD', start='2017-01-01', progress=False, auto_adjust=True)['Close'].squeeze().dropna()
on = btc > btc.shift(20)
out = [f'BTC-USD daily {btc.index[0].date()}..{btc.index[-1].date()}']
def win(start_dow, days):
    i = np.where(btc.index.dayofweek == start_dow)[0]
    i = i[(i + days < len(btc))]
    d = btc.index[i]
    return pd.DataFrame({'r': btc.values[i + days] / btc.values[i] - 1, 'on': on.values[i]}, index=d)
W = win(4, 3)            # Fri -> Mon (3 calendar days, the IBIT closed weekend plus Monday)
K = win(1, 3)            # Tue -> Fri control, same length
for lab, X in (('weekend Fri->Mon', W), ('weekday Tue->Fri', K)):
    for era, g in (('2017-19', X[:'2019']), ('IS 20-23', X['2020':'2023']), ('OOS 24+', X['2024':])):
        g = g[g.on]; r = g.r * 100
        ps = (np.clip(-.05 - g.r, 0, .05) * 100)
        out.append(f'{lab:18s} trend on {era:9s} n {len(g):3d} med {r.median():+5.2f}% p5 {r.quantile(.05):+6.2f}% '
                   f'<=-5% {(g.r <= -.05).mean():5.1%} <=-10% {(g.r <= -.10).mean():5.1%} worst {r.min():+6.2f}% '
                   f'| 95/90 put spread avg payoff {ps.mean():.3f}% of notional, sum {ps.sum():.1f}')
print('\n'.join(out)); open('engine/reports/btc_weekend_hedge.txt', 'w').write('\n'.join(out) + '\n')

"""Fetch Cboe VX monthly futures settlement histories (free CSVs, cdn.cboe.com) for idea 65 into engine/.cache/cboe_vx/.
Monthly expiry = the Wednesday 30 days before the third Friday of the next month (one day earlier on holidays: tried as fallback)."""
import os, time, urllib.request, pandas as pd
D = 'engine/.cache/cboe_vx'; os.makedirs(D, exist_ok=True)
U = 'https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_{}.csv'
got = 0
for m in pd.period_range('2019-06', '2027-09', freq='M'):
    nx = (m + 1).to_timestamp(); fr = [d for d in pd.date_range(nx, nx + pd.offsets.MonthEnd(0)) if d.weekday() == 4][2]
    exp = fr - pd.Timedelta(days=30)
    for c in (exp, exp - pd.Timedelta(days=1)):
        p = f'{D}/VX_{c:%Y-%m-%d}.csv'
        if os.path.exists(p): got += 1; break
        try:
            x = urllib.request.urlopen(U.format(f'{c:%Y-%m-%d}'), timeout=30).read()
            if x.startswith(b'Trade Date'):
                open(p, 'wb').write(x); got += 1; break
        except Exception as e:
            pass
        time.sleep(.3)
    else:
        print('missing', m, exp.date())
print('files', got, len(os.listdir(D)))

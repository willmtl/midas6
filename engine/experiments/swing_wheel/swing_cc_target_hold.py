# swing_cc_target.py variant: on target-hit trades keep the shares and the call to expiry (shares called at the strike if
# the expiry close is above it, else held and valued at the expiry close); time-stop exits still buy the call back.
# Reads engine/reports/swing_cc_target_rows.csv. Output appended to engine/reports/swing_cc_target.txt
import pandas as pd
import engine.data as D
R = pd.read_csv('engine/reports/swing_cc_target_rows.csv', parse_dates=['d_in'])
for i, z in R[R.r >= .195].iterrows():
    e = z.d_in + pd.Timedelta(days=int(z.dte)); en = D.bars_5m(z.t, str(z.d_in.date())).open.iloc[0]
    R.loc[i, 'new'] = min(D.bars_5m(z.t, str(e.date())).close.iloc[-1], en * (1 + z.k)) / en - 1 + z.bid
R['pnl'] = R.new - R.r; R['oos'] = R.d_in >= '2024-01-01'
for m, g in R.groupby('m'):
    for o, h in g.groupby('oos'):
        t = h[h.r >= .195]
        print(f"hold to expiry, strike +{m:.0%} {'OOS' if o else 'IS '} n {len(h):3d} sum {h.pnl.sum() * 100:+6.1f} "
              f"big {(h.r >= .15).mean() * 100:.0f}%->{(h.new >= .15).mean() * 100:.0f}% worst change {h.pnl.min() * 100:+5.1f} "
              f"| target trades n {len(t)} sum {t.pnl.sum() * 100:+.1f} worst {t.pnl.min() * 100:+.1f} | ex-2020 {h.pnl[h.d_in >= '2021'].sum() * 100:+.1f}")

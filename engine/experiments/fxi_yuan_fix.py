# List 11 #10: FXI after an unexpected yuan fixing. CFETS USD/CNY central parity (chinamoney.com.cn CcprHisNew, curl'd
# monthly to engine/.cache/cfets/usdcny_YYYYMM.json), set 09:15 Beijing = ~21:15 ET the evening before the US session of
# the same date. Frozen forecast = the previous US date's FRED DEXCHUS (noon NY USD/CNY spot, ~9h before the fix);
# surprise = (fix - forecast) % minus its own mean over the previous 20 fixes (the PBoC's steady counter-cyclical gap
# is expected), z by the previous 60 fixes' std. z > 0 = weaker-than-expected yuan.
# Effect: FXI US open -> close on the fix's date (the Hong Kong session is already in FXI's open gap, so this is the
# move after the US open net of HK) and open -> next close. Share effect first; options only if it holds IS 2020-23 and
# OOS 2024+ and is not top-event driven. Output: engine/reports/fxi_yuan_fix.txt
import glob, json, numpy as np, pandas as pd
import engine.data as D
fx = {}
for f in glob.glob('engine/.cache/cfets/usdcny_*.json'):
    for r in json.load(open(f))['records']: fx[pd.Timestamp(r['date'])] = float(r['values'][0])
fix = pd.Series(fx).sort_index()
spot = D.fred('DEXCHUS').dropna(); spot.index = pd.to_datetime(spot.index)
b = D.bars('FXI'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
F = pd.DataFrame({'fix': fix})
F['fc'] = [spot[spot.index < d].iloc[-1] if (spot.index < d).any() else np.nan for d in F.index]
F['gap'] = (F.fix / F.fc - 1) * 100
F['s'] = F.gap - F.gap.shift(1).rolling(20, 15).mean()
F['z'] = F.s / F.s.shift(1).rolling(60, 40).std()
F = F.join(pd.DataFrame({'oc': b.close / b.open - 1, 'oc2': b.close.shift(-1) / b.open - 1, 'gapo': b.open / b.close.shift(1) - 1}), how='inner').dropna()
F[['oc', 'oc2', 'gapo']] *= 100
F['per'] = np.where(F.index < '2020', '2016-19', np.where(F.index < '2024', 'IS 2020-23', 'OOS 2024+'))
out = [f'fixes matched to FXI sessions: {len(F)} ({F.index.min():%Y-%m-%d}..{F.index.max():%Y-%m-%d}); surprise z, + = weaker yuan; FXI returns in %']
for c in ('oc', 'oc2', 'gapo'):
    out.append(f'\n{c} ({"open->close" if c == "oc" else "open->next close" if c == "oc2" else "overnight gap incl. HK, for reference"})')
    for per, g in F.groupby('per'):
        hi, lo, mid = g[g.z > 1.5][c], g[g.z < -1.5][c], g[g.z.abs() <= 1.5][c]
        ls = pd.concat([-hi, lo])   # short FXI after weaker-yuan surprise, long after stronger
        ex = ls.drop(ls.abs().nlargest(max(1, len(ls) // 10)).index)
        out.append(f"  {per:10s} z>1.5 n {len(hi):3d} median {hi.median():+.2f} up {(hi > 0).mean():.0%} | z<-1.5 n {len(lo):3d} median {lo.median():+.2f} up {(lo > 0).mean():.0%} | "
                   f"rest median {mid.median():+.2f} | rule sum {ls.sum():+6.2f} median {ls.median():+.2f} win {(ls > 0).mean():.0%} ex-top10% {ex.sum():+6.2f} | "
                   f"rank corr(z, r) {g.z.rank().corr(g[c].rank()):+.3f}")
print('\n'.join(out)); open('engine/reports/fxi_yuan_fix.txt', 'w').write('\n'.join(out) + '\n')
F.to_csv('engine/reports/fxi_yuan_fix_rows.csv')

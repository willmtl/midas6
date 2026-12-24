"""Ideas 5-9, 11, 12, 16, 17 (engine/reports/new_ideas_2026-12-24.md): signal gates on the weekly 0.20-delta put and the weekly
double calendar (0.15 delta, 7/30 DTE). Feature known at the entry's 15:50 (return-based ones lagged a day). Terciles cut on
2020-23 entries, the worst IS tercile skipped (direction picked IS only), read OOS 2024+.
  /tmp/run.sh engine/experiments/ideas25/gates.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
from feats import load, calendar
s, D, px, adj, f = load()
lag = ['rv20', 'garch', 'hmm_hi', 'cusum', 'semi', 'turb', 'turb_pct', 'ar_shift', 'ewma']
F = f.copy(); F[lag] = f[lag].shift(1)
F['vrp'] = F.iv7 ** 2 - F.rv20 ** 2
F['iv_garch'] = F.ivp20 / F.garch
days = sorted(D); fr = fridays(days)
W = weekly_puts(D, px, fr)
p = f'{C}/ideas25_cal.parquet'
K = pd.read_parquet(p) if os.path.exists(p) else calendar(D, px, fr)
K.to_parquet(p)
feats = {'5 variance risk premium (MFIV7^2 - RV20^2)': 'vrp', '6 implied / GARCH forecast vol': 'iv_garch',
         '7 HMM high-vol state prob': 'hmm_hi', '8 CUSUM vol change-point alarm': 'cusum', '9 vol-of-vol (20d sd of dATM30)': 'volvol',
         '11 skew steepening (d 25d-put minus ATM)': 'dskew', '12 downside/upside semivariance': 'semi',
         '16 turbulence percentile': 'turb_pct', '17 absorption ratio shift': 'ar_shift'}
out = ['Signal gates on the weekly 0.20-delta put (W) and weekly double calendar (K). Buckets: IS-cut terciles.',
       stats(W.ret, label='W base'), stats(K.ret, label='K base')]
summ = []
for nm, c in feats.items():
    out.append(f'\n== {nm} [{c}]')
    for lbl, R in (('W', W), ('K', K)):
        x = F[c].reindex(R.index)
        isx = x[R.index <= IS_END].dropna()
        if x.nunique() <= 3:                   # binary feature
            b = x.fillna(0).round().astype(int)
        else:
            q1, q2 = isx.quantile([1 / 3, 2 / 3])
            b = pd.Series(np.where(x < q1, 0, np.where(x < q2, 1, 2)), R.index).where(x.notna())
        for per, m in (('IS', R.index <= IS_END), ('OOS', R.index > IS_END)):
            g = R.ret[m].groupby(b[m])
            out.append(f'  {lbl} {per:3s} ' + '  '.join(f'b{int(k)}: n {len(v):3d} mean {v.mean()*1e4:+6.1f}bp med {v.median()*1e4:+5.1f} worst {v.min()*1e2:+5.2f}% sum {v.sum()*1e2:+6.2f}%'
                                                    for k, v in g))
        mis = R.ret[R.index <= IS_END].groupby(b[R.index <= IS_END]).mean()
        if len(mis) < 2:
            continue
        bad = mis.idxmin()
        gated = R.ret.where(b != bad, 0.0)
        out.append('  ' + stats(gated, label=f'{lbl} skip IS-worst bucket b{int(bad)}'))
        ob, og = R.ret[R.index > IS_END], gated[R.index > IS_END]
        sh = lambda r: r.mean() / r.std() * 52 ** .5
        summ.append(f'{nm[:48]:48s} {lbl} skip b{int(bad)}: OOS Sharpe {sh(og):5.2f} vs {sh(ob):5.2f}, OOS sum {og.sum()*1e2:+6.2f}% vs {ob.sum()*1e2:+6.2f}%,'
                    f' OOS worst {og.min()*1e2:+.2f}% vs {ob.min()*1e2:+.2f}%, IS Sharpe {sh(gated[R.index<=IS_END]):5.2f} vs {sh(R.ret[R.index<=IS_END]):5.2f}')
out += ['\nSUMMARY (OOS 2024+ is the verdict; IS picked the bucket)'] + summ
report('gates', out)

"""combo_is_fit.py plus every weak stream tested 2026-12-23 (CEF discount L/S, FX carry, ETF trend 252/126/63, filtered
short VXX if FRED answers): many low-correlated streams, weights fit on IS only (0.05 grid), judged on OOS 2024+."""
import contextlib, io, runpy
SRC = open('engine/experiments/swing_wheel/combo_is_fit.py').read(); cut = SRC.index('wv = np.zeros')
exec(SRC[:cut])
def run(path):
    with contextlib.redirect_stdout(io.StringIO()):
        return runpy.run_path(path)
D_ = 'engine/experiments/swing_wheel/'
extra = {'fx carry': run(D_ + 'fx_carry.py')['p']}
ns = run(D_ + 'cef_discount.py')
for k, wd in ns['streams'].items(): extra[f'cef {k[:12]}'] = ns['book'](wd)['2016':]
for L, x in pd.read_parquet('engine/.cache/etf_trend_streams.parquet').items(): extra[f'etf trend {L}'] = x
try:
    ns = run('engine/experiments/vix_etp.py'); on = ns['on']
    extra['vix short filt'] = (ns['r_short'] - ns['cash']).where(on, 0)    # excess: drop the T-bill leg
except Exception as e: print("vix skipped:", type(e).__name__)
for k, x in extra.items(): X[k] = x[~x.index.duplicated()].reindex(r.index).fillna(0)
X.to_parquet('engine/.cache/combo_all_X.parquet')
for c in X: print(f"  {c:26s} IS {sh(X[c][IS]):5.2f} OOS {sh(X[c][OOS]):5.2f} corr {X[c][IS].corr(r[IS]):5.2f}")
exec(SRC[cut:])

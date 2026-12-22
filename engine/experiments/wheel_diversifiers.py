"""Final QQQ wheel next to a crisis diversifier, rebalanced daily (same frame as wheel_gold_mix): w on the wheel + g on
the ETF, anything over 1.0 borrowed at T-bill + 1.5%, edge = CAGR minus the wheel's own leverage frontier at equal max
DD. ETFs: TLT, IEF (Treasuries), DBMF, KMLM (managed futures), BTAL (anti-beta), TAIL (put ladder), GLD (reference).
Total return: raw close plus cash dividends on the ex-date. Common window 2021+ (KMLM inception Dec 2020; DV_START
overrides, DV_TK picks ETFs, DV_LEV adds levered BTAL/GLD mixes), frontier recomputed on that window.
IS ..2023 | OOS 2024+."""
src = open('engine/experiments/wheel_gates10.py').read()
exec(src[:src.index('C = {')])
import os
W = sess[max(sess.searchsorted(pd.Timestamp(os.environ.get('DV_START', '2021-01-01'))) - 1, 0):]   # from the prior close: base 1.0, first in-window session kept
rw = wheel(bt, 'QQQ', **base)[0].reindex(W).pct_change().fillna(0)
cost = (data.fred('DTB3').reindex(W).ffill() / 100 + 0.015) / 252
cost.iloc[0] = 0   # base day


def tr(tk):
    b = data.bars(tk, '2016-01-01')
    c, k = b.adj_close, b.adj_close / b.close   # split-adjusted close; k puts the raw cash dividend on the same basis
    dv = data.dividends(tk)
    d = pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum() if len(dv) else pd.Series(dtype=float)
    r = (c + d.reindex(c.index).fillna(0) * k) / c.shift(1) - 1
    r = r.reindex(W).fillna(0)
    r.iloc[0] = 0   # base day (prior close)
    return r


mix = lambda r, w, g: (1 + w * rw + g * r - max(w + g - 1, 0) * cost).cumprod()
F = {k: stats(mix(rw * 0, k, 0)) for k in np.arange(0.5, 2.55, 0.05)}
fdd, fc = np.array([-F[k]['max_dd'] for k in F]), np.array([F[k]['cagr'] for k in F])
o = np.argsort(fdd)
edge = lambda e: (stats(e)['cagr'] - np.interp(-stats(e)['max_dd'], fdd[o], fc[o])) * 100
IS2, OOS2 = W[W.year <= 2023], W[W >= '2023-12-29']   # OOS from the 2023 year-end close
print('[2021+ | IS 2021-23 | OOS 2024+] cagr / sharpe / max dd, edge vs 2021+ frontier at equal DD')
print(f"  wheel alone           {f(mix(rw * 0, 1, 0))} | {f(mix(rw * 0, 1, 0)[IS2])} | {f(mix(rw * 0, 1, 0)[OOS2])}")
for tk in os.environ.get('DV_TK', 'TLT IEF DBMF KMLM BTAL TAIL GLD').split():
    r = tr(tk)
    print(f" {tk}: corr with wheel {rw.corr(r):+.2f}, own CAGR {stats((1 + r).cumprod())['cagr'] * 100:+.1f}%")
    for w, g in ((0.9, 0.1), (0.8, 0.2), (1, 0.1), (1, 0.2), (1, 0.3)):
        e = mix(r, w, g)
        print(f"  wheel {w:.1f} + {tk:4s} {g:.1f}  {f(e)} edge {edge(e):+5.2f} | {f(e[IS2])} | {f(e[OOS2])}", flush=True)
if 'DV_LEV' in os.environ:   # levered wheel + BTAL (+ GLD) to the wheel's own DD
    rb, rg = tr('BTAL'), tr('GLD')
    for w, b, g in ((1.2, 0.3, 0), (1.3, 0.3, 0), (1.4, 0.35, 0), (1.5, 0.4, 0), (1.0, 0.2, 0.1), (1.2, 0.3, 0.15), (1.4, 0.35, 0.15)):
        e = (1 + w * rw + b * rb + g * rg - max(w + b + g - 1, 0) * cost).cumprod()
        print(f"  wheel {w:.1f} + BTAL {b:.2f} + GLD {g:.2f}  {f(e)} edge {edge(e):+5.2f} | {f(e[IS2])} | {f(e[OOS2])}", flush=True)

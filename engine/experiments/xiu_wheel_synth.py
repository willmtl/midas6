"""Synthetic XIU.TO (S&P/TSX 60 ETF) wheel next to the synthetic QQQ wheel, same rules (wheel_synth_crash.py: 7-day 0.20
put, 0.50 call on down days, m 1.422 calibrated to the real QQQ wheel). No XIU option history: implied vol = VIX x the
median XIU/SPY 20-day realized-vol ratio x m. MX (m-x.ca) quotes of 2026-12-17 check the level: their mid IV vs the model.
half: XIU bid/ask is ~$0.15 wide on ~$51 (2026-12-17), so each sale also gives up 0.14% of spot (QQQ's spread is in m).
Shortcuts: US T-bill as cash rate (CAD bills run lower), no dividend yield in the option prices, local currency."""
import numpy as np
import yfinance as yf
from engine.experiments import wheel_synth_crash as w

M = 1.422
y = yf.download(['XIU.TO', 'SPY', '^VIX'], start='1999-03-10', auto_adjust=True, progress=False)['Close']
y.index = y.index.tz_localize(None)
x, spy = y['XIU.TO'].dropna(), y['SPY'].dropna()
rv = lambda s: np.log(s).diff().rolling(20).std() * np.sqrt(252)
ratio = (rv(x) / rv(spy).reindex(x.index)).median()
x_iv = (y['^VIX'].reindex(x.index).ffill() * ratio / 100).bfill()
bs0 = w.bs


def run(S, iv, half, start, end=None):
    w.S, w.iv, w.r = S, iv, w.r.reindex(S.index).ffill().fillna(0.03)
    w.bs = lambda s, k, v, rr, right: max(bs0(s, k, v, rr, right) - half * s, 0.0)
    e = w.sim(M, True, start, end)
    w.bs = bs0
    return e


if __name__ == '__main__':
    # MX 2026-12-17 09:54 spot 51.45: Jan 15 (29d) 48.00 put 0.13/0.28, 46.00 put 0.05/0.18; Dec 31 (14d) 50.00 put 0.17/0.33
    from engine import vol
    for k, mid, d in ((48.0, 0.205, 29), (46.0, 0.115, 29), (50.0, 0.25, 14)):
        print(f"MX {d}d {k} put mid IV {float(vol.implied_vol(np.array([mid]), 51.45, np.array([k]), np.array([d / 365]), 'P', 0.03)[0]):.3f}")
    print(f"model IV today: VIX x {ratio:.2f} = {x_iv.iloc[-1]:.3f}, x m = {x_iv.iloc[-1] * M:.3f}")
    bh = lambda S, a, b: S[a:b] / S[a:b].iloc[0]
    q = (w.S, w.iv)
    for lab, a, b in (('2002+', '2002-01-02', None), ('2002-11', '2002-01-02', '2011-12-31'), ('2012-19', '2012-01-02', '2019-12-31'),
                      ('2020-03+', '2020-03-02', None)):
        print(lab, '(cagr / sharpe / max dd)')
        print('  XIU buy-hold      ', w.st(bh(x, a, b)))
        print('  XIU wheel mid     ', w.st(run(x, x_iv, 0.0, a, b)))
        print('  XIU wheel at bid  ', w.st(run(x, x_iv, 0.0014, a, b)))
        print('  QQQ wheel (synth) ', w.st(run(*q, 0.0, a, b)))

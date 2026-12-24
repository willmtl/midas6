"""Sharpe-3 round 42: more wheel items on the live QQQ wheel (lev 1, cached chains), written to _wheel_r42.csv for backend/sharpe3_round41.py.
10 sticky strike (after a down close, the prior session's 0.20-delta strike); 4 ITM covered call (call delta .65/.75); 12 semivariance delta (trailing 21d down/up semivariance above its IS median: 0.15 put, else 0.25);
11 skew steepening (7d 0.20-delta put IV minus 0.50-delta put IV rose / fell vs the prior session: sell only then);
25 conformal strike (strike = spot * (1 + 10% quantile of trailing 252 vol-normalized 5-session returns * current 21d vol));
24 meta-labeling (logistic on 5d return, 21d vol, VXN; label = next 5 sessions return > -2.5%; fit IS, sell only where p > IS 30th pct)."""
import dataclasses
import numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
T = bt.t['QQQ']
base_puts = ~pd.Series(earnings_block(bt.sessions), sess)
run = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cap=208_627, lev=1.0,
                        **{'puts': base_puts, 'cd': 0.5, **k})[0]
IS = sess <= '2022-12-31'
c = T.close.reindex(sess).ffill()
r = c.pct_change()
vol = r.rolling(21).std()


def pick7(f, g):
    g = g[(g.bid > 0) & (g.delta.abs() <= 0.5)]
    if not len(g):
        return g
    dte = (pd.to_datetime(g.expiration) - pd.Timestamp(f)).dt.days
    return g[dte == dte.iloc[(dte - 7).abs().argmin()]]


def by_put(key):  # key(f, g) -> row label among the 7d puts, or None for the default pick
    def choose(f, right, g, sh, cash):
        if right != 'P' or g is None:  # no surface that day: default pick
            return None
        g = pick7(f, g)
        k = key(f, g) if len(g) else None
        return None if k is None else (g.loc[k], int(cash // (g.loc[k].strike * 100)))
    return choose


dn = r.clip(upper=0).pow(2).rolling(21).sum() / r.clip(lower=0).pow(2).rolling(21).sum()
semi = dn.shift(1) > dn[IS].median()
semi_d = lambda f, g: (g.delta.abs() - (0.15 if semi.get(pd.Timestamp(f), False) else 0.25)).abs().idxmin()
z5 = (c.shift(-5) / c - 1).shift(5) / vol.shift(5)  # realized 5-session return ending today, normalized by vol at its start
q10 = z5.rolling(252, min_periods=126).quantile(.1)
conf = lambda f, g: (g.strike - g.spot * (1 + q10.get(pd.Timestamp(f), np.nan) * vol.get(pd.Timestamp(f), np.nan))).abs().idxmin() \
    if np.isfinite(q10.get(pd.Timestamp(f), np.nan)) else None

sk, k20 = {}, {}
for d in sess:
    try:
        g = pick7(d, T.surface(d, 'P', bt.rate[d]))
        sk[d] = g.iv.loc[(g.delta.abs() - .2).abs().idxmin()] - g.iv.loc[(g.delta.abs() - .5).abs().idxmin()] if len(g) else np.nan
        k20[d] = g.strike.loc[(g.delta.abs() - .2).abs().idxmin()] if len(g) else np.nan
    except Exception:
        sk[d] = np.nan
dsk = pd.Series(sk).diff()
k20 = pd.Series(k20).shift(1)  # 10 sticky strike: after a down close, sell the strike the 0.20 delta pointed at the session before
sticky = lambda f, g: (g.strike - k20.get(pd.Timestamp(f), np.nan)).abs().idxmin() if r.get(pd.Timestamp(f), 0) < 0 and np.isfinite(k20.get(pd.Timestamp(f), np.nan)) else None

vxn = pd.read_csv('_vxn.csv', index_col=0, parse_dates=True).value.reindex(sess).ffill()
X = pd.DataFrame({'r5': c / c.shift(5) - 1, 'vol': vol, 'vxn': vxn / 100})
y = (c.shift(-5) / c - 1 > -.025).astype(float)
ok = X.notna().all(axis=1) & c.shift(-5).notna()
m, s = X[IS & ok].mean(), X[IS & ok].std()
Z = np.c_[np.ones(len(X)), ((X - m) / s).fillna(0)]
w = np.zeros(Z.shape[1])
for _ in range(3000):  # logistic regression, gradient descent on IS rows only
    p = 1 / (1 + np.exp(-Z[IS & ok] @ w))
    w -= .1 * Z[IS & ok].T @ (p - y[IS & ok].values) / (IS & ok).sum()
P = pd.Series(1 / (1 + np.exp(-Z @ w)), sess)
print('meta-label weights', np.round(w, 2), flush=True)

V = {'call delta .65': {'cd': .65}, 'call delta .75': {'cd': .75}, 'semivariance delta': {'choose': by_put(semi_d)},
     'skew steepening only': {'puts': base_puts & (dsk > 0)}, 'skew flattening only': {'puts': base_puts & (dsk <= 0)},
     'conformal strike': {'choose': by_put(conf)}, 'sticky strike after down days': {'choose': by_put(sticky)}, 'meta-label p > IS 30th pct': {'puts': base_puts & (P > P[IS].quantile(.3))}}
import os
out = pd.read_csv('_wheel_r42.csv', index_col=0, parse_dates=True) if os.path.exists('_wheel_r42.csv') else pd.DataFrame()
for name, k in V.items():
    if name not in out:  # resume: variants are saved one by one
        out[name] = run(**k).pct_change()
        out.to_csv('_wheel_r42.csv')
    print(name, 'done', flush=True)

# Sharpe 4 search, idea #5 (Vasquez 2017 IV term slope): 99 stocks with cached EOD chains. On each month's first session,
# IV ~ ATM straddle mid / (0.8 K sqrt(T)) for the expiries nearest 30 and 55 DTE; slope = IV55 - IV30. Long top quintile,
# short bottom quintile, equal weight, hold one month, 10 bp/side, short borrow 1%/yr. Judged on excess Sharpe, IS/OOS.
import glob, os, numpy as np, pandas as pd
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
def iv(c, d):
    c = c.assign(m=(c.bid + c.ask) / 2, dte=(pd.to_datetime(c.expiration) - d).dt.days)
    c = c[(c.bid > 0) & (c.dte >= 7)]
    out = {}
    for tgt in (30, 55):
        e = c.loc[(c.dte - tgt).abs().idxmin(), 'expiration'] if len(c) else None
        x = c[c.expiration == e].pivot_table(index='strike', columns='right', values='m')
        x = x.dropna()
        if x.shape[1] < 2 or x.empty: return None
        k = (x.iloc[:, 0] - x.iloc[:, 1]).abs().idxmin(); t = c.loc[c.expiration == e, 'dte'].iloc[0]
        out[tgt] = (t, x.loc[k].sum() / (0.8 * k * np.sqrt(t / 365)))
    return out[55][1] - out[30][1] if out[55][0] - out[30][0] >= 14 else None
rows = []
for tk in sorted(os.listdir('engine/.cache/chain_eod')):
    for p in glob.glob(f'engine/.cache/chain_eod/{tk}/*.parquet'):
        if '_dte' in p: continue
        c = pd.read_parquet(p); c['date'] = pd.to_datetime(c['date'])
        for d in c.groupby(c.date.dt.to_period('M')).date.min():
            v = iv(c[c.date == d], d)
            if v is not None: rows.append((d.to_period('M'), tk, v))
S = pd.DataFrame(rows, columns=['m', 'tk', 's']).drop_duplicates(['m', 'tk']).pivot(index='m', columns='tk', values='s')
print(f"{S.shape[1]} names, {S.shape[0]} months, median names/month {S.notna().sum(1).median():.0f}")
RT = {}
for tk in S.columns:
    try: RT[tk] = tr(tk)
    except Exception: pass
RT = pd.DataFrame(RT)['2020':]; RT = RT[~RT.index.duplicated()]
q = S.rank(1, pct=True); W = (q >= .8).astype(float).div((q >= .8).sum(1), axis=0) - (q <= .2).astype(float).div((q <= .2).sum(1), axis=0)
w = W.reindex(RT.index.to_period('M')).set_axis(RT.index).fillna(0)        # signal at the month's first close, trade the next day
p = (w.shift() * RT.fillna(0)).sum(1) - .001 * w.diff().abs().sum(1) - .01 / 252 * w.clip(upper=0).abs().sum(1)
f = rf.reindex(p.index).fillna(0); r = E.pct_change().dropna()
def st(x):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; eq = (1 + y).cumprod()
        out.append(f"{((eq.iloc[-1]) ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f}")
    return " | ".join(out)
print("                   all                  | IS 2020-23            | OOS 2024+")
print("slope L/S alone  ", st(p)); print("reversed (S/L)   ", st(-p - .002 * w.diff().abs().sum(1)))
ix = r.index.intersection(p.index); print(f"corr to stack {r[ix].corr(p[ix]):.2f}")
for k in (.5, 1, 2): print(f"stack + {k}x L/S  ", st(r[ix] + k * p[ix]))
print("stack            ", st(r[ix]))
m = p.resample('ME').apply(lambda x: (1 + x).prod() - 1); print(f"best 3 months share of total: {m.nlargest(3).sum() / m.sum() * 100:.0f}%")

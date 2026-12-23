# Sharpe 4 search, untested idea #1: SPAC trust arbitrage, long only. No trust/NAV data: a SPAC common = ticker whose '<ticker>U'
# unit traded in the past 5 sessions (units delist at the merger) (Polygon grouped bars keep delisted names). Buy below D (trust ~$10 + accrual), sell at
# >= X or when the price leaves 9.0-10.6 (deal pop / liquidation). Equal weight, 20 bp/side, idle cash at rf. Judged ex-bills.
import glob, pandas as pd, numpy as np
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
fs = sorted(glob.glob('engine/.cache/grouped/*.parquet'))
g = pd.concat([x[['ticker', 'close', 'volume']].set_axis(['T', 'c', 'v'], axis=1).assign(d=pd.Timestamp(p[-18:-8])) for p in fs
               if 'close' in (x := pd.read_parquet(p)).columns])
g = g[g['T'].str.fullmatch(r'[A-Z]{3,5}')]
units = set(g.loc[g['T'].str.endswith('U'), 'T'].str[:-1]) & set(g.loc[g['T'].str.endswith('W'), 'T'].str[:-1])  # unit + warrant siblings
C = g[g['T'].isin(units)].pivot_table(index='d', columns='T', values='c').sort_index()
V = g[g['T'].isin(units)].pivot_table(index='d', columns='T', values='v').reindex(C.index)
U = g[g['T'].str.endswith('U') & g['T'].str[:-1].isin(units)].assign(T=lambda x: x['T'].str[:-1]).pivot_table(index='d', columns='T', values='c').reindex(C.index)
live = U.notna().rolling(5, min_periods=1).max().astype(bool)                         # unit traded this week: not merged yet
C = C[~C.index.duplicated()]; f = rf.reindex(C.index).ffill().fillna(0)
ret = C.pct_change(fill_method=None).clip(-.5, 1).fillna(0)
print(f"{len(units)} unit tickers, {live.any().sum()} SPAC commons, {fs[0][-18:-8]} to {fs[-1][-18:-8]}")
r = E.pct_change().dropna()
def st(x):
    out = []
    for a, b_ in ((None, None), ('2017', '2019'), ('2020', '2023'), ('2024', None)):
        y = x[a:b_]
        if len(y) < 20: out.append(' ' * 30); continue
        ex = y - f.reindex(y.index).fillna(0); eq = (1 + y).cumprod()
        out.append(f"{((eq.iloc[-1]) ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
print("                    all                         | 2017-19                       | IS 2020-23                    | OOS 2024+")
liq = ((V * C).rolling(20, min_periods=5).median() > 2e5) & (ret.rolling(60, min_periods=20).std() < .005)  # $200k/day, pre-deal calm
for D, X in ((9.90, 10.05), (9.80, 10.00), (9.95, 10.10)):
    inn = (C < D) & live & liq & (C > 9.0)
    out = (C >= X) | (C > 10.6) | (C < 9.0) | ~live
    h = inn.astype(float).where(inn | out).ffill().fillna(0).where(C.notna(), 0)          # hold from entry until exit
    w = h.div(h.sum(1).clip(lower=1), axis=0).mul(np.minimum(1, h.sum(1) / 20), axis=0)  # equal weight, <=5%/name
    cash = 1 - w.sum(1)
    p = (w.shift() * ret).sum(1) + cash.shift().fillna(1) * f - .002 * w.diff().abs().sum(1)
    p = p['2017-02':]
    print(f"D={D} X={X} names held med {h.sum(1).median():.0f}, invested {w.sum(1).mean()*100:.0f}%")
    print("  alone       ", st(p))
    ix = r.index.intersection(p.index); q = p[ix] - f[ix]                                  # excess stream, funded at rf
    print(f"  corr {r[ix].corr(q):.2f}")
    for k in (1, 3):
        print(f"  stack+{k}x ex ", st(r[ix] + k * q))
    big = p - f; print(f"  top 1% days share of excess P&L {big[big >= big.quantile(.99)].sum() / big.sum() * 100:.0f}%")
print("stack         ", st(r))
# diagnostic: which names/days drive the D=9.9 losses
D, X = 9.90, 10.05
inn = (C < D) & live & liq & (C > 9.0); out = (C >= X) | (C > 10.6) | (C < 9.0) | ~live
h = inn.astype(float).where(inn | out).ffill().fillna(0).where(C.notna(), 0)
cn = (h.shift() * ret).astype(float)
print("worst names (sum of held daily returns):"); print(cn.sum().nsmallest(8).round(2).to_string())
k = cn.stack(); print("worst held days:"); print(k.nsmallest(8).round(3).to_string())
t = k.nsmallest(1).index[0]; print(C[t[1]].loc[:t[0]].tail(4).to_string(), "| unit", U[t[1]].loc[:t[0]].tail(4).round(2).tolist())
# upper bound: a redeemer never eats the merger-day crash -> floor held daily returns at -3% (optimistic; no vote dates)
for D, X in ((9.90, 10.05), (9.80, 10.00)):
    inn = (C < D) & live & liq & (C > 9.0); out = (C >= X) | (C > 10.6) | (C < 9.0) | ~live
    h = inn.astype(float).where(inn | out).ffill().fillna(0).where(C.notna(), 0).astype(float)
    w = h.div(h.sum(1).clip(lower=1), axis=0).mul(np.minimum(1, h.sum(1) / 20), axis=0)
    p = ((w.shift() * ret.clip(lower=-.03)).sum(1) + (1 - w.sum(1)).shift().fillna(1) * f - .002 * w.diff().abs().sum(1))['2017-02':]
    ix = r.index.intersection(p.index); q = p[ix] - f[ix]
    print(f"UPPER BOUND D={D} X={X} alone", st(p)); print(f"  corr {r[ix].corr(q):.2f}  stack+1x ex", st(r[ix] + q)); print("  stack+3x ex", st(r[ix] + 3 * q))
# gross vs cost (last loop's D=9.8 X=10.0, floored): excess gross of the 20 bp/side
c = (.002 * w.diff().abs().sum(1))['2017-02':]; gx = p + c - f.reindex(p.index)
sh = lambda x: x.mean() / x.std() * 252 ** .5
print(f"GROSS excess {gx.mean()*252*100:.2f}%/yr Sharpe {sh(gx):.2f} (2017-19 {sh(gx[:'2019']):.2f}, IS {sh(gx['2020':'2023']):.2f}, OOS {sh(gx['2024':]):.2f}); cost {c.mean()*252*100:.2f}%/yr")

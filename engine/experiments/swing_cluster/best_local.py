# Local combination: real QQQ wheel (5 offsets) + RSI(2) 15-ETF carve-out + BTC 20d trend (gated QQQ>200d or not) + hedged cluster book.
import pandas as pd, numpy as np, yfinance as yf, itertools
E = pd.read_pickle("dd_wheel.pkl"); idx = E[(1.0, 0)].index
D = pd.read_pickle("opt.pkl"); tb = pd.Series(D["tb"], index=D["days"]).reindex(idx).ffill().fillna(0)
E15 = ['SPY','QQQ','XLU','XLP','XLV','IWM','DIA','XLK','XLF','XLI','XLB','XLY','XLE','EFA','EEM']
Cx = yf.download(E15 + ['BTC-USD'], start='2018-01-01', progress=False, auto_adjust=True)['Close']
btc = Cx.pop('BTC-USD'); Cx = Cx.dropna(how='all')
d = Cx.diff(); rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())
ent, ex = (rs < 10) & (Cx > Cx.rolling(200).mean()), Cx > Cx.rolling(5).mean()
H = pd.DataFrame(0.0, Cx.index, E15)
for a in E15:
    on = False
    for t in Cx.index:
        on = (on and not ex.at[t, a]) or (not on and ent.at[t, a]); H.at[t, a] = float(on)
W = H / 15
RR = ((W.shift() * Cx.pct_change()).sum(1) - 5e-4 * W.diff().abs().sum(1)).reindex(idx).fillna(0)
N2 = W.shift().sum(1).reindex(idx).fillna(0)
b = btc.dropna(); sig = (b > b.shift(20)).shift(1).fillna(False)
BT = (b.pct_change() * sig).fillna(0); BT = (1 + BT).groupby(BT.index.normalize()).prod() - 1
BT = (1 + BT).cumprod().reindex(idx, method='ffill').pct_change().fillna(0)
q = Cx.QQQ; U = (q > q.rolling(200).mean()).shift(1).reindex(idx).fillna(False).astype(bool)
CL = pd.read_csv("cluster_sleeve.csv", index_col=0, parse_dates=True).x_hedged_K20.reindex(idx).fillna(0)
def m(r):
    e = (1 + r).cumprod(); return 100*(e.iloc[-1]**(252/len(r))-1), r.mean()/r.std()*np.sqrt(252), 100*(e/e.cummax()-1).min()
def mix(j, rsi, bw, gate, cl):
    rw = E[(1.0, j)].pct_change().fillna(0)
    base = (1 - rsi * N2).clip(lower=0) * rw + rsi * RR        # RSI2 slots paid from the wheel's cash
    g = U if gate else pd.Series(True, idx)
    return base + bw * g * (BT - tb / 252 - .015 / 252) + cl * CL   # BTC on borrowed money (T-bill + 1.5%)
rows = []
for rsi, bw, gate, cl in itertools.product((0, 1), (0, .05, .1), (False, True), (0, .5, 1)):
    if bw == 0 and gate: continue
    R = [mix(j, rsi, bw, gate, cl) for j in range(5)]
    a = [m(r) for r in R]; i_ = [m(r[:'2023']) for r in R]; o = [m(r['2024':]) for r in R]
    rows.append(dict(rsi2=rsi, btc=bw, btc_only_above200=gate, cluster=cl, cagr=np.mean([x[0] for x in a]), sharpe=np.mean([x[1] for x in a]),
                     worst_dd=min(x[2] for x in a), is_sh=np.mean([x[1] for x in i_]), oos_cagr=np.mean([x[0] for x in o]), oos_sh=np.mean([x[1] for x in o]), oos_dd=min(x[2] for x in o)))
T = pd.DataFrame(rows).round(2); pd.set_option('display.width', 220)
print(T.sort_values('is_sh', ascending=False).head(12).to_string(index=False))
print('\nreference rows'); print(T[(T.btc==0)&(T.cluster==0)].to_string(index=False))
print('\ncorr wheel/RSI2 %.2f wheel/BTC %.2f wheel/cluster %.2f; RSI2 avg invested %.0f%%' % (E[(1.0,0)].pct_change().corr(RR), E[(1.0,0)].pct_change().corr(BT), E[(1.0,0)].pct_change().corr(CL), 100*N2.mean()))
T.to_csv("best_local.csv", index=False)

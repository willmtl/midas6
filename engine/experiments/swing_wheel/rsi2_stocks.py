"""RSI(2) dip-buy on single stocks: stock_factors.py's point-in-time universe (top 500 US stocks by dollar volume each
January, delisted names included). Live rule (RSI(2) < 10 above SMA200, exit close > SMA5), 1/15 of capital per name,
scaled down when more than 15 fire at once; 10 bp a side. Alone, vs the stack, and next to the live 15-ETF RSI2."""
SRC = open('engine/experiments/stock_factors.py').read(); exec(SRC[:SRC.index('lr = np.log(c)')])
import yfinance as yf
d = c.diff(); rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())
ent = ((rs < 10) & (c > c.rolling(200).mean()) & live).values; ex = (c > c.rolling(5).mean()).values
H = np.zeros(c.shape)
for j in range(c.shape[1]):
    on = False
    for i in range(c.shape[0]):
        on = (on and not ex[i, j] and live.values[i, j]) or (not on and ent[i, j]); H[i, j] = on
H = pd.DataFrame(H, c.index, c.columns); n = H.sum(1)
W = H.div(np.maximum(n, 15), axis=0)                                   # 1/15 each, never over 100%
p = ((W * r.fillna(0)).sum(1) - .001 * W.diff().abs().sum(1)).shift(1).dropna()   # r = next day's return: book on the earned day
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
f = yf.download('BIL', start='2016-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
st = E.pct_change().reindex(p.index); ix = st.dropna().index
p, st, fr = p[ix], st[ix], f.reindex(ix).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
row = lambda x: f"all {sh(x):5.2f} IS {sh(x[:'2023']):5.2f} OOS {sh(x['2024':]):5.2f}"
e = p - fr * W.sum(1).shift(1).reindex(ix).fillna(0); eq = (1 + p).cumprod(); m = p.resample('ME').sum()
print(f"stocks RSI2: ex {row(e)} | %/yr {p.mean()*252*100:.2f} maxDD {(eq/eq.cummax()-1).min()*100:.2f}% avg invested {W.sum(1).mean()*100:.0f}% corr {p.corr(st):.2f}")
print(f"   by year %: {(p.groupby(p.index.year).sum()*100).round(2).to_dict()}; worst month {m.min()*100:.2f}%, best 3 share {m.nlargest(3).sum()/m.sum():.2f}")
for k in (.5, 1, 2): print(f"stack + {k}x ex {row(st - fr + k * e)}")
print("stack ex", row(st - fr))

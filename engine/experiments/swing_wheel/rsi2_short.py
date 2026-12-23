"""Mirror of the live RSI(2) dip-buy as a short stream on the same 15 ETFs: short when RSI(2) > 90 (a) below SMA200,
(b) anywhere; cover when the close < SMA5. -1/15 of capital per ETF, 5 bp a side, 0.5%/yr borrow. Control: the live long
rule with the same code. yfinance total-return closes from 2018 (stack 2019+); bills = BIL."""
import numpy as np, pandas as pd, yfinance as yf
T = ['SPY', 'QQQ', 'XLU', 'XLP', 'XLV', 'IWM', 'DIA', 'XLK', 'XLF', 'XLI', 'XLB', 'XLY', 'XLE', 'EFA', 'EEM']
C = yf.download(T + ['BIL'], start='2017-06-01', progress=False, auto_adjust=True)['Close']
R = C[T].pct_change(); f = C['BIL'].pct_change()
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
def rsi2(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); return 100 - 100 / (1 + u / v)
def book(side, trend):
    H = pd.DataFrame(0.0, C.index, T)
    for a in T:
        x = C[a]; s200 = x.rolling(200).mean(); s5 = x.rolling(5).mean(); rs = rsi2(x)
        ent = (rs < 10) & (x > s200) if side > 0 else (rs > 90) & ((x < s200) if trend else True)
        ex = x > s5 if side > 0 else x < s5; on = False
        for d in C.index:
            on = (on and not ex[d]) or (not on and ent[d]); H.at[d, a] = float(on)
    W = side * H / 15
    return ((W.shift() * R).sum(1) - 5e-4 * W.diff().abs().sum(1) - (.005 / 252 * H.shift().sum(1) / 15 if side < 0 else 0)
            - (W.shift().sum(1) * f).fillna(0))           # excess over bills: a long book is funded at the bill rate
st = E.pct_change().dropna(); fr = f.reindex(st.index).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
row = lambda x: f"all {sh(x):5.2f} IS {sh(x[:'2023']):5.2f} OOS {sh(x['2024':]):5.2f}"
L = book(1, True).reindex(st.index).fillna(0)
for name, z in (('long (control)', L), ('short < SMA200', book(-1, True).reindex(st.index).fillna(0)), ('short any', book(-1, False).reindex(st.index).fillna(0))):
    m = z.resample('ME').sum()
    print(f"{name}: ex {row(z)} | %/yr {z.mean()*252*100:.2f} corr stack {z.corr(st):.2f} corr long {z.corr(L):.2f} | worst month {m.min()*100:.2f}% best3 share {m.nlargest(3).sum()/m.sum():.2f}")
    print(f"   stack + long + 1x ex {row(st - fr + L + z) if name[0] == 's' else '-'} | stack + 1x ex {row(st - fr + z)}")
print("stack ex", row(st - fr))

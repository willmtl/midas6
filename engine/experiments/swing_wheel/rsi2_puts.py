"""RSI(2) dip-buy expressed as a short ATM put instead of shares, on the 8 live ETFs with cached chains (2020+).
Same signal as live (RSI(2) < 10 above SMA200, exit close > SMA5). On entry sell the put nearest spot on the first expiry
>= 7 DTE at the bid; marked at mid daily; closed at the ask on the exit signal, at intrinsic on expiry (re-sold if the
signal is still on). Cash-secured: P&L / strike, 1/15 of capital per ETF. Shares on the same days as the control.
Quotes are EOD chain_eod (not 15:50): optimistic on fills."""
import os, numpy as np, pandas as pd, yfinance as yf
MID = os.environ.get('MID') == '1'           # MID=1: fills at mid (cost-free reference)
TK = ['SPY', 'QQQ', 'IWM', 'XLE', 'XLF', 'XLI', 'XLP', 'XLV']
C = yf.download(TK + ['BIL'], start='2019-01-01', progress=False, auto_adjust=False)['Close']
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
f = C['BIL'].pct_change()            # shortcut: BIL price return ignores its distributions; only shifts every stream alike
def rsi2(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); return 100 - 100 / (1 + u / v)
P, S = {}, {}
for tk in TK:
    ch = pd.concat(pd.read_parquet(p) for p in sorted(__import__('glob').glob(f'engine/.cache/chain_eod/{tk}/*.parquet')))
    ch = ch[(ch.right == 'P') & (ch.ask > 0)].assign(mid=lambda d: (d.bid + d.ask) / 2).set_index(['date', 'expiration', 'strike'])
    ch = ch[~ch.index.duplicated()].sort_index()
    days = ch.index.get_level_values(0).unique().sort_values()
    x = C[tk].dropna(); ent = (rsi2(x) < 10) & (x > x.rolling(200).mean()); ex = x > x.rolling(5).mean()
    pnl = pd.Series(0.0, days); on_s = pd.Series(0.0, days); on, pos = False, None
    for d in days:
        if d not in x.index: continue
        s = x[d]
        if pos:                                   # mark, expire or close
            K, e, last = pos
            if d >= e:
                pnl[d] += -(max(K - s, 0) - last) / K; pos = None
            else:
                q = ch.loc[(d, e, K)] if (d, e, K) in ch.index else None
                m = q.mid if q is not None else last
                if on and ex[d]:
                    pnl[d] += -((q.ask if q is not None and not MID else m) - last) / K; pos = None
                else:
                    pnl[d] += -(m - last) / K; pos = (K, e, m)
        if on: on_s[d] = 1.0
        on = (on and not ex[d]) or (not on and ent[d])
        if on and pos is None:
            c = ch.loc[d].reset_index(); c = c[(c.expiration - d).dt.days >= 7]
            if len(c):
                c = c[c.expiration == c.expiration.min()]; c = c.iloc[(c.strike - s).abs().argsort()[:1]].iloc[0]
                if c.bid > 0:
                    pnl[d] += -(c.mid - c.bid) / c.strike * (not MID); pos = (c.strike, c.expiration, c.mid)
    P[tk] = pnl / 15
    S[tk] = on_s.shift().fillna(0) * (x.pct_change().reindex(days).fillna(0) - f.reindex(days).fillna(0)) / 15
P, S = pd.DataFrame(P).fillna(0).sum(1), pd.DataFrame(S).fillna(0).sum(1)
r = E.pct_change().reindex(P.index).fillna(0); fr = f.reindex(P.index).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
row = lambda x: f"all {sh(x):5.2f} IS {sh(x[:'2023']):5.2f} OOS {sh(x['2024':]):5.2f}"
for name, z in (('puts', P), ('shares', S)):
    eq = (1 + z).cumprod()
    print(f"{name}: ex {row(z)} | %/yr {z.mean()*252*100:.2f} maxDD {(eq/eq.cummax()-1).min()*100:.2f}% corr {z.corr(r):.2f} | stack + 1x ex {row(r - fr + z)} | + 2x {row(r - fr + 2 * z)}")
    m = z.resample('ME').sum(); print(f"   worst month {m.min()*100:.2f}%, best 3 months share {m.nlargest(3).sum()/m.sum():.2f}, worst 3 {m.nsmallest(3).sum()*100:.2f}%")
print("stack ex", row(r - fr))

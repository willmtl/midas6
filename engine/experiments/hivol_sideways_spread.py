"""Monthly 0.20/0.05 put spread (~30 DTE, held to expiry) on high-vol stocks (trailing 126d vol >= 40%), split each month
into terciles of the trailing 6-month efficiency ratio (|net move| / path length; low = sideways). Versus the naked 0.20
put (cash-secured). Chain-cache names (survivor-biased), EOD chains: sell at the bid, buy at the ask, plus a mid row.
Book: each month equal weight across the tercile's trades; spread return on max risk, naked return on strike. 2026-12-21."""
import os, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
DOC = __doc__
ETFS = {"QQQ", "SPY", "IWM", "TLT", "GLD", "QLD", "TQQQ", "XSP", "XLE", "XLF", "XLI", "XLP", "XLV"}
bt = Backtest(universe=["QQQ"]); cfg = bt.cfg; years = range(bt.sessions[0].year, bt.sessions[-1].year + 1)
fee = cfg.costs.option_per_contract / 100
rows = []
for tk in sorted(set(os.listdir(data.ROOT / 'chain_eod')) - ETFS):
    try: t = Ticker(tk, bt.spy_close, cfg, years)
    except Exception: continue
    a = t.bars.adj_close; r = np.log(a).diff(); S = t.close
    for d in a.index[126:][a.index[126:].to_series().dt.month.diff().fillna(1) != 0]:   # first session of each month
        if d < pd.Timestamp('2020-03-01'): continue
        past = r[:d].iloc[-126:]; rv = past.std() * 252 ** .5
        if rv < 0.40: continue
        try: surf = t.surface(d, 'P', bt.rate.get(d, 0))
        except Exception: continue
        sh = pick(surf, 0.20, 30, (0.10, 0.30), cfg.costs)
        if sh is None: continue
        lg = pick(surf[surf.expiration == sh.expiration], 0.05, 30, (0.02, 0.08), cfg.costs)
        x = S[:sh.expiration]
        if lg is None or lg.strike >= sh.strike or x.index[-1] < sh.expiration - pd.Timedelta(days=4) or any(d < s <= sh.expiration for s in t.splits): continue
        Se = x.iloc[-1]; w = sh.strike - lg.strike; pay = max(sh.strike - Se, 0) - max(lg.strike - Se, 0)
        cr, crm = sh.bid - lg.ask - 2 * fee, (sh.bid + sh.ask - lg.bid - lg.ask) / 2 - 2 * fee
        rows.append((tk, d, rv, abs(past.sum()) / past.abs().sum(), (cr - pay) / (w - cr), (crm - pay) / (w - crm), (sh.bid - fee - max(sh.strike - Se, 0)) / sh.strike))
df = pd.DataFrame(rows, columns=['tk', 'd', 'rv', 'er', 'spread', 'spread mid', 'naked'])
df['side'] = df.groupby('d').er.transform(lambda e: pd.qcut(e.rank(method='first'), 3, labels=False) if len(e) >= 3 else 1).map({0: 'sideways', 1: 'mid', 2: 'trending'})
def st(m):
    f = lambda m: "%6.2f / %5.2f / %6.2f" % (((1 + m).prod() ** (12 / len(m)) - 1) * 100, m.mean() / m.std() * 12 ** .5, ((1 + m).cumprod() / (1 + m).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(m)} | {f(m[:'2023'])} | {f(m['2024':])}"
out = [DOC, f"trades {len(df)}, names {df.tk.nunique()}, months {df.d.nunique()}", f"{'':30s} all CAGR/Sharpe/DD         | IS 2020-23                 | OOS 2024+                  | trades  P(loss)  P(max loss)"]
for side in ('sideways', 'mid', 'trending'):
    g = df[df.side == side]
    for col in ('spread', 'spread mid', 'naked'):
        m = g.groupby(g.d.dt.to_period('M')).apply(lambda x: x[col].mean()); m.index = m.index.to_timestamp()
        out.append(f"{side + ' ' + col:30s} {st(m)} | {len(g):6d} {(g[col] < 0).mean() * 100:6.1f}% {(g[col] <= -0.99).mean() * 100:6.1f}%")
print('\n'.join(out)); open('engine/reports/hivol_sideways_spread.txt', 'w').write('\n'.join(out) + '\n')

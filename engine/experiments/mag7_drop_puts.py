"""Mag 7 put after a drop: each month's first session, a name down >= X% from its 252-session high sells a -0.20 put
~30 DTE (cash-secured, held to expiry, sell at the bid). EOD chains at the close. Per-trade return on strike, versus every
month regardless of drop. 2026-12-21."""
import numpy as np, pandas as pd
from engine.backtest import Backtest, Ticker, pick
DOC = __doc__
bt = Backtest(universe=["QQQ"]); cfg = bt.cfg; years = range(bt.sessions[0].year, bt.sessions[-1].year + 1)
fee = cfg.costs.option_per_contract / 100; rows = []
for tk in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA"):
    t = Ticker(tk, bt.spy_close, cfg, years); a = t.bars.adj_close; S = t.close; dd = (a / a.rolling(252, min_periods=126).max() - 1).shift(1)
    for d in a.index[a.index.to_series().dt.month.diff().fillna(1) != 0]:
        if d < pd.Timestamp('2020-03-01') or np.isnan(dd[d]): continue
        try: sh = pick(t.surface(d, 'P', bt.rate.get(d, 0)), 0.20, 30, (0.10, 0.30), cfg.costs)
        except Exception: continue
        x = S[:sh.expiration] if sh is not None else None
        if sh is None or x.index[-1] < sh.expiration - pd.Timedelta(days=4) or any(d < s <= sh.expiration for s in t.splits): continue
        rows.append((tk, d, -dd[d] * 100, sh.bid / sh.strike * 100, (sh.bid - fee - max(sh.strike - x.iloc[-1], 0)) / sh.strike * 100, x.iloc[-1] < sh.strike))
df = pd.DataFrame(rows, columns=['tk', 'd', 'drop %', 'premium %', 'ret %', 'assigned'])
out = [DOC, f"{'drop from 1y high':18s} {'trades':>6s} {'names':>5s} {'premium %':>9s} {'mean ret %':>10s} {'P(loss) %':>9s} {'worst %':>8s} {'ann. ret %':>10s} | IS <2024 n / mean | OOS 2024+ n / mean"]
for X in (0, 10, 20, 30, 40, 50):
    g = df[df['drop %'] >= X]
    if not len(g): out.append(f">= {X}%: none"); continue
    f = lambda h: f"{len(h)} / {h['ret %'].mean():.2f}" if len(h) else "0"
    out.append(f">= {X:2d}%{'':13s} {len(g):6d} {g.tk.nunique():5d} {g['premium %'].mean():9.2f} {g['ret %'].mean():10.2f} {(g['ret %'] < 0).mean() * 100:9.1f} {g['ret %'].min():8.2f} {((1 + g['ret %'].mean() / 100) ** 12 - 1) * 100:10.1f} | {f(g[g.d < '2024'])} | {f(g[g.d >= '2024'])}")
out.append("worst 8 trades:\n" + df.nsmallest(8, 'ret %').round(2).to_string(index=False))
print('\n'.join(out)); open('engine/reports/mag7_drop_puts.txt', 'w').write('\n'.join(out) + '\n')

"""Does the mega-cap contrarian book (mega_contrarian: earnings while down 20/30/40%+ with revenue falling, 5 slots,
60 sessions) add to the final QQQ wheel (earnings skip, exp_same, lev 1)? Two ways:
- overlay on margin: wheel + k x book, the book's invested share pays the T-bill rate + 1% borrow;
- mix: (1 - k) wheel + k book, no margin.
Bar: +2-3 CAGR points without a deeper max drawdown, and better than simply running the wheel at a higher leverage
with the same drawdown (constant leverage usually wins, see margin-timing study). Book events exclude 2020 (mega_news
leaves 2020 out), so 2020 is not a fair year for the book. Run mega_contrarian first.
  deck-stack exec backend -- python -m engine.experiments.wheel_contrarian_addon"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.run import OUT
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
earn = ~pd.Series(earnings_block(bt.sessions), sess)
f = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"


def run(lev):
    return wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                 puts=earn, lev=lev)[0].reindex(sess).ffill().fillna(CAP)


def show(name, e):
    s, t = stats(e), stats(e['2020-12-31':])   # windows from the prior year-end close
    print(f"{name:34} {f(s)}   2021+ {f(t)}   2024+ CAGR {stats(e['2023-12-29':])['cagr'] * 100:6.2f}")


wr = run(1.0).pct_change().fillna(0)
bk = pd.read_csv(OUT / "mega_news" / "contrarian_book.csv", index_col=0, parse_dates=True).reindex(sess).fillna(0)
rate = bt.rate.reindex(sess).fillna(0)
print("CAGR % / Sharpe / max DD %   (full from 2020-03, then 2021+, 2024+ CAGR)")
show("final wheel lev 1.0", (1 + wr).cumprod())
for lev in (1.1, 1.2, 1.3, 1.4):
    show(f"final wheel lev {lev}", run(lev))
for b in ("d20", "d30", "d40"):
    r, inv = bk[f"{b}_ret"], bk[f"{b}_inv"]
    show(f"book {b} alone", (1 + r).cumprod())
    print(f"  corr with wheel daily {wr.corr(r):+.2f}")
    for k in (0.25, 0.5, 1.0):
        show(f"  wheel + {k} x {b} on margin", (1 + wr + k * (r - inv * (rate + 0.01) / 252)).cumprod())
    for k in (0.2, 0.4):
        show(f"  {1 - k:.1f} wheel + {k} {b} mix", (1 + (1 - k) * wr + k * r).cumprod())

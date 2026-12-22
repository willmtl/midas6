"""Dip sleeve + the flagship's A/D divergence (accumulation/distribution line up over 63 sessions while the price fell):
buy a Mag 7 name x% off its ATH only when A/D diverges at that close; sell back within 1% of the ATH."""
import dataclasses, pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
from engine.experiments.income_etfs import total_return   # adj_close is split-only: the held slot earns dividends
M7 = ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = bt.sessions; tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
B = {k: data.bars(k) for k in M7}
def leg(tk, x, ad):
    b = B[tk]; a = b.adj_close; off = (1 - a / a.cummax()) * 100
    adl = (((b.close - b.low) - (b.high - b.close)) / (b.high - b.low)).fillna(0).mul(b.volume).cumsum()
    div = (adl.diff(63) > 0) & (a.diff(63) < 0)
    pos, inn = [], False
    for d in off.index: inn = (off[d] >= x and (div[d] or not ad)) if not inn else off[d] > 1; pos.append(inn)
    pos = pd.Series(pos, off.index).shift(1, fill_value=False).reindex(sess).fillna(False)
    return total_return(tk, "2019-01-01")[0].pct_change().reindex(sess).fillna(0).where(pos, tb), pos.mean()
w = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5)[0].pct_change().fillna(0)
res = {}
for x in (20, 25, 30):
    for ad in (False, True):
        L = [leg(k, x, ad) for k in M7]; r = sum(l[0] for l in L) / 7; s, c = stats((1 + r).cumprod()), stats((1 + 0.82 * w + 0.18 * r).cumprod())
        res[f'{x}% off{" + A/D div" if ad else ""}'] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, time_in=sum(l[1] for l in L) / 7 * 100,
                                                         combo_cagr=c['cagr'] * 100, combo_sharpe=c['sharpe'], combo_dd=c['max_dd'] * 100)
print(pd.DataFrame(res).T.round(2).to_string())

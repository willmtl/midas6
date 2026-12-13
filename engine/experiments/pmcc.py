"""Poor man's covered call on QQQ with the wheel's leftover cash. The final wheel runs on $208,623 minus the sleeve; the
sleeve (10.7% = the cash 3 contracts leave idle today) buys a ~1-year call (LEAPS, `ld` delta) at the next session's
ask, sells it at the bid once it has <= 90 days left and buys a new one the same session, and sells 7-day calls
against it (`cd` delta, always or only on the wheel's down+intra days), settled at intrinsic on the expiry close.
Sleeve cash earns T-bills; the LEAPS is marked at its bid, the short call at intrinsic. Benchmark: QQQ shares.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/pmcc.py"""
import dataclasses, types, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.leaps_dip import COSTS, chain_day, marks

CAP, SLV = 208623, round(208623 * 0.107)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, S = bt.t['QQQ'], bt.t['QQQ'].close
sess = [d for d in bt.sessions if d in S.index]
sig = rules(bt, 'QQQ')['down+intra']
split = {pd.Timestamp(d): x / f for d, f, x in zip(*data.splits('QQQ')[["execution_date", "split_from", "split_to"]].T.values)}


def pmcc(ld=0.80, cd=0.30, on_sig=False, short=True):
    cash, lg, sc, eq = SLV, None, None, {}
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if sc and d >= sc["exp"]:                                     # short call settles at intrinsic
            cash -= max(S[d] - sc["k"], 0) * 100 * sc["n"]; sc = None
        if i + 1 < len(sess):
            f = sess[i + 1]
            if lg and (lg["exp"] - f).days <= 90:                         # roll the LEAPS: sell at the bid, rebuy below
                cash += lg["val"].asof(f) * 100 * lg["n"]; lg = None
            if lg is None:
                ns = types.SimpleNamespace(chain={f: chain_day('QQQ', f, "call")}, close=S)
                row = pick(Ticker._surface(ns, f, "C", bt.rate.get(f, 0)), ld, 365, (ld - 0.15, ld + 0.15), COSTS)
                n = int(cash // (row.ask * 100)) if row is not None else 0
                if n:
                    v = marks('QQQ', row.expiration, row.strike, f, min(row.expiration, sess[-1]), split, "call", "bid")
                    lg = dict(n=n, k=row.strike, exp=pd.Timestamp(row.expiration), val=v.where(v > 0).ffill().combine_first(pd.Series({d: row.bid, f: row.bid})))   # bought for f, marked from d
                    cash -= row.ask * 100 * n
            if short and lg and sc is None and (sig.get(d, False) or not on_sig):
                row = pick(t.surface(f, "C", bt.rate[f]), cd, 7, (cd - 0.1, cd + 0.1), bt.cfg.costs)
                if row is not None and row.strike > lg["k"]:
                    sc = dict(n=lg["n"], k=row.strike, exp=pd.Timestamp(row.expiration)); cash += row.bid * 100 * lg["n"]
        eq[d] = cash + (lg["val"].asof(d) * 100 * lg["n"] if lg and d >= lg["val"].index[0] else 0) - (max(S[d] - sc["k"], 0) * 100 * sc["n"] if sc else 0)
    return pd.Series(eq)


blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda cap: wheel(bt, 'QQQ', sig, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=cap, puts=~blk)[0]
base, rest = W(CAP), W(CAP - SLV)
V = {'LEAPS 0.80 only': pmcc(short=False), 'PMCC 0.80 / 0.30 weekly': pmcc(), 'PMCC 0.80 / 0.20 weekly': pmcc(cd=0.20),
     'PMCC 0.80 / 0.50 on down+intra': pmcc(cd=0.50, on_sig=True), 'PMCC 0.70 / 0.30 weekly': pmcc(ld=0.70),
     'QQQ shares': SLV * S.reindex(base.index) / S[base.index[0]]}
res = {'final wheel': stats(base)}
for k, e in V.items():
    res[f'sleeve: {k}'] = stats(e.reindex(base.index).ffill())
    res[f'wheel + {k}'] = stats(rest + e.reindex(base.index).ffill())
out = pd.DataFrame({k: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100) for k, s in res.items()}).T
print(out.round(2).to_string())

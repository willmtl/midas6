"""Poor man's covered call on QQQ with the wheel's leftover cash. The final wheel runs on $208,623 minus the sleeve; the
sleeve (10.7% = the cash 3 contracts leave idle today) buys a ~1-year call (LEAPS, `ld` delta) at the next session's
ask, sells it at the bid once it has <= 90 days left and buys a new one the same session, and sells 7-day calls
against it (`cd` delta, always or only on the wheel's down+intra days), settled at intrinsic on the expiry close.
Sleeve cash earns T-bills; the LEAPS is marked at its bid, the short call at intrinsic. Benchmark: QQQ shares. Arg `v2`: 200-day trend filter, 2-year 0.90 LEAPS rolled at 180 days, a 29% sleeve.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/pmcc.py [v2]"""
import dataclasses, types, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
from engine.config import Config
import sys
from engine.experiments.wheel import wheel, rules, stats, earnings_block, quote, fquote
from engine.experiments.leaps_dip import COSTS, chain_day, marks
from engine.experiments.income_etfs import total_return

CAP, SLV = 208623, round(208623 * 0.107)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, S = bt.t['QQQ'], bt.t['QQQ'].close
sess = [d for d in bt.sessions if d in S.index]
sig = rules(bt, 'QQQ')['down+intra']
up = S > S.rolling(200).mean()                                       # trend filter: close above its 200-day average
split = {pd.Timestamp(d): x / f for d, f, x in zip(*data.splits('QQQ')[["execution_date", "split_from", "split_to"]].T.values)}
QTR = total_return("QQQ", "2019-01-01")[0]                            # QQQ shares benchmark with dividends (S is the raw close)


def pmcc(ld=0.80, cd=0.30, on_sig=False, short=True, dte=365, roll=90, trend=False, slv=SLV, take=None):
    cash, lg, sc, eq = slv, None, None, {}
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if sc and d >= sc["exp"]:                                     # short call settles at intrinsic
            cash -= max(S[d] - sc["strike"], 0) * 100 * sc["n"]; sc = None
        if i + 1 < len(sess):
            f = sess[i + 1]
            if lg and ((lg["exp"] - f).days <= roll or (trend and not up[d])):   # roll / trend exit: sell at the bid
                cash += lg["val"].asof(f) * 100 * lg["n"]; lg = None
                if sc:                                                    # buy back the short call at the ask
                    q = fquote(t, bt, f, sc); cash -= (q.ask if q is not None else max(S[f] - sc["strike"], 0)) * 100 * sc["n"]; sc = None
            if lg is None and (up[d] or not trend):
                ns = types.SimpleNamespace(chain={f: chain_day('QQQ', f, "call")}, close=S)
                row = pick(Ticker._surface(ns, f, "C", bt.rate.get(f, 0)), ld, dte, (ld - 0.15, ld + 0.15), COSTS)
                n = int(cash // (row.ask * 100)) if row is not None else 0
                if n:
                    v = marks('QQQ', row.expiration, row.strike, f, min(row.expiration, sess[-1]), split, "call", "bid")
                    lg = dict(n=n, k=row.strike, exp=pd.Timestamp(row.expiration), val=v.where(v > 0).ffill().combine_first(pd.Series({d: row.bid, f: row.bid})))   # bought for f, marked from d
                    cash -= row.ask * 100 * n
            if take and sc and f < sc["exp"]:                              # king: roll once `take` of the sold extrinsic is gone
                q = quote(t, bt, f, sc)
                if q is not None and q.ask - max(S[f] - sc["strike"], 0) <= (1 - take) * sc["ext"]:
                    cash -= q.ask * 100 * sc["n"]; sc = None
            if short and lg and sc is None and (sig.get(d, False) or not on_sig):
                c = cd(d) if callable(cd) else cd
                row = pick(t.surface(f, "C", bt.rate[f]), c, 7, (c - 0.1, c + 0.1), bt.cfg.costs)
                if row is not None and row.strike > lg["k"]:
                    sc = dict(n=lg["n"], strike=row.strike, right="C", expiration=row.expiration, exp=pd.Timestamp(row.expiration), ext=row.bid - max(S[f] - row.strike, 0)); cash += row.bid * 100 * lg["n"]
        eq[d] = cash + (lg["val"].asof(d) * 100 * lg["n"] if lg and d >= lg["val"].index[0] else 0) - (max(S[d] - sc["strike"], 0) * 100 * sc["n"] if sc else 0)
    return pd.Series(eq)


blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda cap: wheel(bt, 'QQQ', sig, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=cap, puts=~blk)[0]
base, rest = W(CAP), W(CAP - SLV)
V = {'trend: LEAPS 0.80 / 0.30 weekly': pmcc(trend=True), '2y 0.90, roll at 180 days / 0.30 weekly': pmcc(ld=0.90, dte=730, roll=180),
     'trend + 2y 0.90, roll at 180 / 0.30 weekly': pmcc(ld=0.90, dte=730, roll=180, trend=True), 'trend + 2y 0.90, roll at 180, no short calls': pmcc(ld=0.90, dte=730, roll=180, trend=True, short=False),
     'QQQ shares': SLV * QTR.reindex(base.index) / QTR[base.index[0]]} if 'v2' in sys.argv else {'LEAPS 0.80 only': pmcc(short=False), 'PMCC 0.80 / 0.30 weekly': pmcc(), 'PMCC 0.80 / 0.20 weekly': pmcc(cd=0.20),
     'PMCC 0.80 / 0.50 on down+intra': pmcc(cd=0.50, on_sig=True), 'PMCC 0.70 / 0.30 weekly': pmcc(ld=0.70),
     'QQQ shares': SLV * QTR.reindex(base.index) / QTR[base.index[0]]}
res = {'final wheel': stats(base)}
for k, e in V.items():
    res[f'sleeve: {k}'] = stats(e.reindex(base.index).ffill())
    res[f'wheel + {k}'] = stats(rest + e.reindex(base.index).ffill())
out = pd.DataFrame({k: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100) for k, s in res.items()}).T
print(out.round(2).to_string())
if 'v2' in sys.argv:                                                   # idea 4: a sleeve big enough for ~1x (29% = 2 contracts left in the wheel)
    big = round(CAP * 0.29); rest2 = W(CAP - big)
    for k, kw in {'29% sleeve: PMCC 0.80 / 0.30 weekly': {}, '29% sleeve: trend + 2y 0.90, roll at 180 / 0.30 weekly': dict(ld=0.90, dte=730, roll=180, trend=True)}.items():
        e = pmcc(slv=big, **kw).reindex(base.index).ffill(); s1, s2 = stats(e), stats(rest2 + e)
        print(k, 'sleeve %.2f / %.2f / %.2f' % (s1['cagr'] * 100, s1['sharpe'], s1['max_dd'] * 100), '| wheel + sleeve %.2f / %.2f / %.2f | %.2f / %.2f' % (
            s2['cagr'] * 100, s2['sharpe'], s2['max_dd'] * 100, s2['cagr 2020-22'] * 100, s2['cagr 2023+'] * 100))
    q = big * QTR.reindex(base.index) / QTR[base.index[0]]; s2 = stats(rest2 + q)
    print('29%% sleeve: QQQ shares | wheel + sleeve %.2f / %.2f / %.2f' % (s2['cagr'] * 100, s2['sharpe'], s2['max_dd'] * 100))
if 'king' in sys.argv:                                                 # Tom King dynamic PMCC (youtube oAYSr8C3bSM): ATM/ITM weekly calls, roll at 80% extrinsic
    dn = S < S.rolling(20).mean()
    K = {'0.80 / 0.30 hold (old)': {}, '0.80 / 0.50 hold': dict(cd=0.50), '0.80 / 0.50 roll at 80%': dict(cd=0.50, take=0.8),
         '0.80 / 0.65 roll at 80%': dict(cd=0.65, take=0.8),
         '0.80 / dynamic 0.65 under 20d SMA else 0.50, roll at 80%': dict(cd=lambda d: 0.65 if dn.get(d, False) else 0.50, take=0.8)}
    sh = (QTR / QTR[base.index[0]]).reindex(base.index).ffill() * CAP
    for k, kw in [('QQQ shares', None)] + list(K.items()):
        e = sh if kw is None else pmcc(slv=CAP, **kw).reindex(base.index).ffill(); s1 = stats(e)
        r = e.pct_change(); h = ' '.join(f"{n}d {100 * (e.shift(-n) / e - 1).mean():+.2f}%" for n in (3, 10, 40))
        print(f"{k:58s} {s1['cagr'] * 100:6.2f} / {s1['sharpe']:.2f} / {s1['max_dd'] * 100:6.2f} | 2020-22 {s1['cagr 2020-22'] * 100:6.2f} 2023+ {s1['cagr 2023+'] * 100:6.2f} | {h}")

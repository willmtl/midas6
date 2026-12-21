"""QQQ A/D (or OBV) distribution put gate on the final wheel (earnings skip, exp_same, lev 1): no new put while QQQ's
volume flow is distributing, judged on the prior session. Flow = line change over n sessions / (avg volume x n), -1..1.
Gates: flow < 0, or flow in the bottom 20% of its own trailing 252 sessions. IS <= 2023, OOS 2024+, and by year.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ad_gate.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
b = bt.t['QQQ'].bars
earn = ~pd.Series(earnings_block(bt.sessions), sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))


CALLS = rules(bt, 'QQQ')['down+intra']


def run(puts, calls=CALLS, pd_=0.20, cd=0.5):
    return wheel(bt, 'QQQ', calls, True, pd_, dte=7, exp_same=True, cd=cd, cap=CAP,
                 puts=puts, lev=1.0)[0].reindex(sess).ffill().fillna(CAP)


def show(name, e):
    yl = e.groupby(e.index.year).last(); yr = yl / yl.shift(1).fillna(e.iloc[0]) - 1   # from the prior year-end close
    print(f"  {name:30s} {f(e)} | {f(e[IS])} | {f(e[OOS])} | " + " ".join(f"{v * 100:5.1f}" for v in yr))


rng = (b.high - b.low).replace(0, np.nan)
lines = {"ad": ((((b.close - b.low) - (b.high - b.close)) / rng).fillna(0) * b.volume).cumsum(),
         "obv": (np.sign(b.close.diff()).fillna(0) * b.volume).cumsum()}
print("[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | yearly % " + " ".join(str(y) for y in sorted(set(sess.year))))
show("final (earnings skip)", run(earn))
for ln, line in lines.items():
    for n in (21, 63):
        flow = (line - line.shift(n)) / (b.volume.rolling(n).mean() * n)
        for gate, dist in (("< 0", flow < 0), ("1y pct < 20%", flow.rolling(252).rank(pct=True) < 0.2)):
            dist = dist.shift(1).reindex(sess).fillna(False).astype(bool)   # known before the session's put
            show(f"{ln}{n} {gate} ({dist.mean():.0%} off)", run(earn & ~dist))

# switch the call / put rules by flow state instead of pausing puts (user 2026-12-15); ad21 and ad63 "< 0" = distributing
print("rule switches (dist = flow < 0 on the prior session)")
for n in (21, 63):
    flow = (lines["ad"] - lines["ad"].shift(n)) / (b.volume.rolling(n).mean() * n)
    dist = (flow < 0).shift(1).reindex(sess).fillna(False).astype(bool)
    sw = lambda a, z: pd.Series(np.where(dist, a, z), sess)
    show(f"ad{n} calls also when dist", run(earn, calls=CALLS | dist.reindex(CALLS.index).fillna(False)))
    show(f"ad{n} calls only when dist", run(earn, calls=CALLS & dist.reindex(CALLS.index).fillna(False)))
    show(f"ad{n} put d .10 dist / .20", run(earn, pd_=sw(0.10, 0.20)))
    show(f"ad{n} put d .20 dist / .30", run(earn, pd_=sw(0.20, 0.30)))
    show(f"ad{n} call d .50 dist / .30", run(earn, cd=sw(0.50, 0.30)))

# controls for the one switch that beat the final on CAGR (ad21 call delta .50 dist / .30)
print("controls")
flow = (lines["ad"] - lines["ad"].shift(21)) / (b.volume.rolling(21).mean() * 21)
dist = (flow < 0).shift(1).reindex(sess).fillna(False).astype(bool)
show("call d .30 always", run(earn, cd=0.30))
show("ad21 call d .30 dist / .50", run(earn, cd=pd.Series(np.where(dist, 0.30, 0.50), sess)))
rs = np.random.default_rng(0)
for k in range(5):     # placebo: same share of .50 days, in random 21-session blocks
    blk = rs.random(len(sess) // 21 + 1) < dist.mean()
    show(f"random blocks .50/.30 #{k}", run(earn, cd=pd.Series(np.where(np.repeat(blk, 21)[:len(sess)], 0.50, 0.30), sess)))

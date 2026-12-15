"""Time of day for the final QQQ wheel's puts: the same contract's bid at 5-minute marks of the fill session vs the EOD bid
the backtest sold at (ThetaData chain_5m). Same strike and expiry, so the bid gap is the whole timing effect. Puts filled
the session after their decision ('next') could be sold any time that day; puts sold on the old put's expiry day
('expiry day', exp_same) only once it is gone, so their early marks are not reachable without closing it first."""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
               puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]
MARKS = ["09:45", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00", "15:30", "15:45", "15:55"]
sold = [l for l in log if l[1] == "sold P"]
exps = {pd.Timestamp(l[4]) for l in sold}
rows = []
for g, _, k, bid, x in sold:
    c = data.chain_5m('QQQ', g.date().isoformat(), x)
    if c is None or not len(c):
        continue
    c = c[(c.right == "P") & (c.strike.astype(float).sub(k).abs() < 1e-6)].copy()
    c["hm"] = pd.to_datetime(c.timestamp.astype(str).str[:19]).dt.strftime("%H:%M")
    b = c.set_index("hm").bid
    rows.append(dict(d=g, eod=bid, kind="expiry day" if g in exps else "next", **{m: b.get(m) for m in MARKS}))
df = pd.DataFrame(rows).dropna()
df = df[df.eod > 0]
for kind, s in df.groupby("kind"):
    print(kind, len(s), "puts of", len(sold))
    print(pd.DataFrame({m: dict(median=(s[m] / s.eod - 1).median(), mean=(s[m] / s.eod - 1).mean(), win=(s[m] > s.eod).mean(),
                                cents=(s[m] - s.eod).mean() * 100) for m in MARKS}).T.round(3).to_string())

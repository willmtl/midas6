"""QQQ, user rule: weekly put on each daily RSI(14) cross down through its EMA14; a new cross with the put in profit closes it
and sells a later weekly; assigned shares held until weekly RSI(14) has been over 70 and crosses down its EMA14 -> sell
the shares (or a weekly call). Next-session fills, 2020-03 to now."""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
x = bt.t["QQQ"].ind
xd = (x.rsi < x.rsi_sig) & (x.rsi.shift() >= x.rsi_sig.shift())
a = x.adj; w = a.resample("W-FRI").last().dropna(); w.index = a.index.to_series().resample("W-FRI").last().dropna().values
wr, ws = ind.rsi(w, 14), ind.ema(ind.rsi(w, 14), 14)
ev, armed = pd.Series(False, w.index), False
for j in range(1, len(w)):                       # armed once weekly RSI > 70, fires on the next weekly cross down
    armed |= wr.iloc[j] > 70
    if armed and wr.iloc[j] < ws.iloc[j] and wr.iloc[j - 1] >= ws.iloc[j - 1]:
        ev.iloc[j], armed = True, False
ev = ev.reindex(a.index, fill_value=False)
never = pd.Series(False, a.index)
bh = a[bt.sessions[0]:]; rows = {"QQQ buy-hold": stats(bh / bh.iloc[0] * 1e6)}
for dl in (0.25, 0.40):
    for nm, kw in (("sell shares", dict(calls=never, exit=ev)), ("weekly call", dict(calls=ev)),
                   ("sell shares, no roll", dict(calls=never, exit=ev, roll=None))):
        rs = kw.pop("roll", xd)
        e, log = wheel(bt, "QQQ", pd_=dl, dte=7, puts=xd, roll_sig=rs, **kw)
        c = lambda k: sum(l[1].startswith(k) for l in log)
        rows[f"{dl} delta, {nm}"] = stats(e) | dict(puts=c("sold P"), rolled=c("rolled"), assigned=c("assigned"), exits=c("sold") - c("sold P") - c("sold C"), calls=c("sold C"))
print(pd.DataFrame(rows).T.round(3).to_string())

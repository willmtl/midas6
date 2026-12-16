"""What expiries do put DTE 6 / 7 / 8 actually sell: expiry weekday, real days out, roll count, assignments,
split by period (to 2022 Mon/Wed/Fri QQQ expiries, 2023+ daily)."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
for dte in (6, 7, 8):
    _, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=dte, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
    df = pd.DataFrame([(pd.Timestamp(x[0]).tz_localize(None), x[1], x[4] if len(x) > 4 else None) for x in log], columns=["d", "ev", "x"])
    for per, sl in (("to 2022", df.d < "2023-01-01"), ("2023+", df.d >= "2023-01-01")):
        g = df[sl]
        p = g[g.ev == "sold P"].copy()
        xp = pd.to_datetime(p.x.astype(str)).dt.tz_localize(None)
        days = (xp - p.d).dt.days
        print(f"dte {dte} {per}: puts {len(p)}, sold on {p.d.dt.day_name().str[:3].value_counts().to_dict()}, expiry {xp.dt.day_name().str[:3].value_counts().to_dict()}, "
              f"days out median {days.median():.0f} mean {days.mean():.1f}, rolled {(g.ev == 'rolled').sum()}, assigned {(g.ev == 'assigned').sum()}, called away {(g.ev == 'called away').sum()}", flush=True)

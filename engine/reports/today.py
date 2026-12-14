import dataclasses
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import MAG7
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7), "2025-06-02")
print("last session", bt.sessions[-1], "regime", bt.regime.iloc[-1])
for k in MAG7:
    x = bt.t[k].ind
    s = (x.rsi < x.rsi_sig) & (x.rsi.shift() >= x.rsi_sig.shift()) & (x.rsi < 50)
    print(k, x.index[-1].date(), f"close {bt.t[k].close.iloc[-1]:.2f} rsi {x.rsi.iloc[-1]:.1f} sig {x.rsi_sig.iloc[-1]:.1f} dd {x.isortino.iloc[-1]:.2f}",
          "last signals", [d.date().isoformat() for d in s[s].index[-2:]])

import dataclasses
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "GOOGL")), "2020-03-02")
t = bt.t["GOOGL"]; print("splits", t.splits)
e, log = wheel(bt, "GOOGL", rules(bt, "GOOGL")["down"])
print([l for l in log if "2022-05" <= str(l[0]) <= "2022-10"])
print(e["2022-07-10":"2022-07-25"].round(0).to_string()); print(t.close["2022-07-12":"2022-07-21"].to_string())

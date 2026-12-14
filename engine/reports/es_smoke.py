from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import event_study as es
bt = Backtest(Config(), "2024-01-02", "2024-06-28", ["SPY", "NVDA", "KO"])
df = es.samples(bt, 10)
print(len(df), df[["put_bp", "call_bp", "stock_pct", "skew_v", "pc_v", "vtr"]].describe().round(2).to_string())
print(es.table(df, "skew").round(2).to_string())

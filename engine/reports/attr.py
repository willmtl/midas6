import sys, pandas as pd
for v in sys.argv[2:]:
    l = pd.read_csv(f"{sys.argv[1]}/ledger_{v}.csv")
    cols = [c for c in ("realized", "stock_realized") if c in l]
    l["pnl"] = l[cols].fillna(0).sum(axis=1) if cols else 0
    l["year"] = l.day.str[:4]
    print(v, "by kind\n", l.groupby("kind").pnl.sum().round(0).loc[lambda s: s != 0].to_string())
    print(v, "by tk (top/bottom)\n", l.groupby("tk").pnl.sum().sort_values().round(0).iloc[[*range(5), *range(-5, 0)]].to_string())
    print(v, "by year\n", l.groupby("year").pnl.sum().round(0).to_string())

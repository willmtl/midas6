import pandas as pd
X = pd.read_csv('engine/reports/earn_spillover_opt_rows.csv', parse_dates=['dL']); X['oos'] = X.dL >= '2024-01-01'
for c in ('short', 'hold', 'rep'):
    v = X[c]; w = v.nsmallest(len(v) // 20)
    print(c, f"mean {v.mean():+.3f} IS {v[~X.oos].mean():+.3f} OOS {v[X.oos].mean():+.3f} | worst5% sum {w.sum():+.1f} of total {v.sum():+.1f} | mean ex-worst5% {v.drop(w.index).mean():+.3f}")

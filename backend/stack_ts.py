# VIX/VIX3M term-structure guard on the leg-grid winners (wheel with main's fixes), threshold and weight neighbours
import stack_guard as sg, pandas as pd
G = pd.concat([pd.read_csv(f"/app/engine/.cache/{f}", index_col=0, parse_dates=True) for f in ("stack_grid.csv", "stack_grid2.csv")], axis=1)
G = G.loc[:, ~G.columns.duplicated()]
ts = sg.X["^VIX"] / sg.X["^VIX3M"]
print("[all 2020-03+ | to 2023 | 2024+ | 2021+] CAGR% DD% Sharpe")
for nm in ("A+3D c3 a1.0 m1", "A+3D c4 a1.0 m2", "A+3D c5 a1.0 m2", "A+3D c4 a1.5 m2", "A+3D c5 a1.5 m2", "A+3D c4 a2.0 m2"):
    sg.r = G[nm].pct_change().dropna().reindex(sg.r.index).fillna(0)
    sg.row(nm, sg.r)
    for th in (1.0, 1.025, 1.05, 1.075, 1.1):
        for w in (.5, .25):
            sg.row(f"  VIX/VIX3M>{th} -> {w}", sg.guard(ts > th, w))

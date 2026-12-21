# Tails / years / VIX/VIX3M guard on the calendar VIX-gate plateau (stack_gate2.csv)
import stack_guard as sg, pandas as pd, numpy as np
G = pd.read_csv("/app/engine/.cache/stack_gate2.csv", index_col=0, parse_dates=True)
ts = sg.X["^VIX"] / sg.X["^VIX3M"]
sh = lambda y: y.mean() / y.std() * np.sqrt(252)
print("[all 2020-03+ | to 2023 | 2024+ | 2021+] CAGR% DD% Sharpe")
for nm in ("A+3D cal vix>13 spr all c6 a1.5", "A+3D cal vix>15 spr all c6 a1.5", "A+3D cal vix>16 spr all c6 a1.5", "A+3D cal vix>15 spr all c5 a1.5", "A+3D cal vix>15 spr vix<25 c6 a1.5"):
    r = G[nm].pct_change().dropna().reindex(sg.r.index).fillna(0); sg.r = r
    sg.row(nm, r)
    for th in (1.05, 1.075):
        sg.row(f"  + VIX/VIX3M>{th} -> 0.5", sg.guard(ts > th, .5))
    s = r.sort_values()
    print(f"  worst day {s.iloc[0]:.1%}, best {s.iloc[-1]:.1%}; Sharpe without best 5 / 10 days {sh(r.drop(s.index[-5:])):.2f} / {sh(r.drop(s.index[-10:])):.2f}; "
          f"best+worst 10 cut {sh(r.drop(s.index[-10:]).drop(s.index[:10])):.2f}")
    m = (1 + r).resample("ME").prod() - 1
    print(f"  worst month {m.min():.1%}, neg months {(m < 0).mean():.0%}; rolling 252d Sharpe min/median {r.rolling(252).apply(sh).min():.2f} / {r.rolling(252).apply(sh).median():.2f}")
    print("  years: " + "  ".join(f"{y} {(1 + g).prod() - 1:+.0%} sh {sh(g):.2f}" for y, g in r.groupby(r.index.year)))

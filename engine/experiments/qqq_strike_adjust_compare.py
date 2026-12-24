"""Stack legs before / after the QQQ 2023-12-27 strike-adjustment fix (engine/backtest.py STRIKE_ADJ): ttt_stack_legs.py output
saved before the fix (ttt_stack_legs_before_adj.parquet) vs rebuilt after. Appends to engine/reports/qqq_strike_adjust_2023.md.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/qqq_strike_adjust_compare.py"""
import numpy as np
import pandas as pd
from engine.data import ROOT

B, A = (pd.read_parquet(ROOT / "studies" / f) for f in ("ttt_stack_legs_before_adj.parquet", "ttt_stack_legs.parquet"))
out = ["| leg | period | run | CAGR | Sharpe | Omega | maxDD | q10 | q50 | q90 | worst |", "|---" * 11 + "|"]
for leg in ("tot", "wheel", "A", "D", "H"):
    for per, sl in (("all", slice(None)), ("IS 2020-23", slice("2020", "2023")), ("OOS 2024+", slice("2024", None))):
        for tag, df in (("before", B), ("after", A)):
            r = df[leg][sl]; eq = (1 + r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25
            om = r.clip(lower=0).sum() / -r.clip(upper=0).sum()
            out.append(f"| {leg} | {per} | {tag} | {100 * (eq.iloc[-1] ** (1 / yrs) - 1):.2f} | {r.mean() / r.std() * 252 ** .5:.2f} | {om:.2f} | "
                       f"{100 * (eq / eq.cummax().clip(lower=1) - 1).min():.2f} | " + " | ".join(f"{100 * x:.3f}" for x in r.quantile([.1, .5, .9])) + f" | {100 * r.min():.2f} |")
d = (A.tot - B.tot)
out += ["", f"sessions changed (|diff| > 1e-6): {int((d.abs() > 1e-6).sum())}, all before 2023-12-27: {int((d[:'2023-12-26'].abs() > 1e-6).sum())}",
        "D leg worst 5 days before: " + ", ".join(f"{k:%Y-%m-%d} {100 * v:.2f}%" for k, v in B.D.nsmallest(5).items()),
        "D leg worst 5 days after:  " + ", ".join(f"{k:%Y-%m-%d} {100 * v:.2f}%" for k, v in A.D.nsmallest(5).items()),
        "tot 2023-12-20..2024-01-10 before/after (%):",
        pd.DataFrame({"before": 100 * B.tot, "after": 100 * A.tot, "D before": 100 * B.D, "D after": 100 * A.D})["2023-12-20":"2024-01-10"].round(2).to_string()]
print("\n".join(out))
open("/app/engine/reports/qqq_strike_adjust_2023.md", "a").write("\n## Measured before / after (stack legs, 16:15 EOD path)\n\n" + "\n".join(out[:2 + 45]) + "\n\n```\n" + "\n".join(out[47:]) + "\n```\n")

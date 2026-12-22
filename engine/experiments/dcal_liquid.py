"""2026-12-22: user idea, open D only when it is liquid. Per 7d cycle, entry spread = (natural - mid debit) / mid debit, both
sides; split cycles by entry-spread quintile and gate on spread <= threshold. Return on debit at mid / half / natural, fees in,
IS < 2024 / OOS 2024+, mean + median + share of top-5 cycles (no-average-verdicts). Tickers as arguments, default QQQ.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/dcal_liquid.py [QQQ AAPL ...]"""
import dataclasses
import sys

import pandas as pd

from engine import data
from engine.backtest import Backtest, Config
from engine.experiments.mag7_dcal import fred
from engine.experiments.wheel_ideas_batch6 import dcal_ret, dcal_weeks

cached = sorted((data.ROOT / "fred").glob("DTB3_????????.parquet"))   # shortcut: latest real FRED copy if one is cached, else Theta rates
data.fred = (lambda s: pd.read_parquet(cached[-1]).set_index("date")["value"].ffill() if s == "DTB3" else fred(s)) if cached else fred
OOS = "2024-01-01"


def row(r):
    top = r.nlargest(5).sum() / r.sum() if r.sum() > 0 else float("nan")
    return f"n {len(r):4d} mean {r.mean():+6.2%} med {r.median():+6.2%} win {(r > 0).mean():4.0%} top5/sum {top:5.0%}"


for tk in sys.argv[1:] or ["QQQ"]:
    print(f"\n######## {tk}")
    df = dcal_weeks(Backtest(dataclasses.replace(Config(), universe=[tk]), "2020-03-02"), 0.15, tk)
    m0 = df.Pmid.str[0] + df.Cmid.str[0]
    sp = (df.Pnat.str[0] + df.Cnat.str[0] - m0) / m0
    q = pd.qcut(sp, 5, labels=False)
    ex = (df.Pmid.str[1] + df.Cmid.str[1] - df.Pnat.str[1] - df.Cnat.str[1]) / m0
    print(f"cost of natural vs mid, % of mid debit: entry mean {sp.mean():.1%} med {sp.median():.1%} | "
          f"exit mean {ex.mean():.1%} med {ex.median():.1%}")
    print("entry spread % of debit, quintile edges:", " ".join(f"{v:.1%}" for v in sp.quantile([0, .2, .4, .6, .8, 1])))
    for phi in (0, 0.5, 1):
        r = dcal_ret(df, phi)
        print(f"-- phi {phi}  all: {row(r)}")
        for k in range(5):
            print(f"   Q{k + 1} spread {sp[q == k].median():5.1%}: {row(r[q == k])}")
        for cut in (0.2, 0.4):
            g = r[sp <= sp[sp.index < OOS].quantile(cut)]      # threshold from IS only (no OOS look-ahead)
            print(f"   gate tightest {cut:.0%}: IS {row(g[g.index < OOS])}\n{'':22}OOS {row(g[g.index >= OOS])}")

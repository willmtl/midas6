"""Seed chain_at()'s per-year bars windows (bars/<tk>_<year>-01-01_<year>-12-31) from a cached full-history bars file when
EODHD refuses the refetch (HTTP 402, 2026-12-22). Same Polygon rows, just sliced; delete the seeded files to refetch.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/_bars_seed.py QQQ SPY"""
import os
import sys
import pandas as pd
from engine.data import ROOT

for tk in sys.argv[1:]:
    full = pd.read_parquet(ROOT / "bars" / f"{tk}_2019-01-01_2026-12-21.parquet")
    for y in range(2020, 2027):
        fp = ROOT / "bars" / f"{tk}_{y}-01-01_{y}-12-{21 if y == 2026 else 31}.parquet"  # 2026: chain_at ends at yesterday
        if not fp.exists():
            _tmp = str(fp) + ".tmp"
            full[f"{y}-01-01":f"{y}-12-31"].to_parquet(_tmp)
            os.replace(_tmp, fp)
            print(fp.name, len(full[f"{y}-01-01":f"{y}-12-31"]))

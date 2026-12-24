"""Daily IBKR borrow snapshot (fee, available shares) for forward borrow-fee tests of the short-squeeze watchlist
(things_to_try: short-squeeze entry, round 2). IBKR's file is current only; history starts with the first snapshot.
Run once a day after the close (not scheduled):
  deck-stack exec backend -- python -m engine.experiments.borrow_snapshot
Writes engine/.cache/borrow/YYYYMMDD.parquet (New York date); an existing file for the day is kept."""
import os, pandas as pd
from pathlib import Path
from engine.experiments.auditor_scan import ibkr_borrow

if __name__ == '__main__':
    p = Path(f'engine/.cache/borrow/{pd.Timestamp.now(tz="America/New_York"):%Y%m%d}.parquet')
    if p.exists(): print('exists', p)
    else:
        df = ibkr_borrow(); p.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(str(p) + '.tmp'); os.replace(str(p) + '.tmp', p)
        print(p, len(df), 'rows,', df.fee.notna().sum(), 'with a fee')

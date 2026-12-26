"""IBIT 5-minute whole-chain NBBO (data.chain_5m) for every session since options listed (2024-11-19),
expirations <= 14 days out (the weekly covered-call window). One ThetaData thread; cached per day/expiration."""
import glob, pandas as pd
from engine import data
for f in sorted(glob.glob(str(data.ROOT / 'chain_1550/IBIT/days/*.parquet'))):
    d = pd.Timestamp(f[-16:-8])
    if d < pd.Timestamp('2024-11-19'): continue
    x = pd.read_parquet(f)
    if not len(x): continue
    for e in sorted(pd.to_datetime(x.expiration).unique()):
        if (e - d).days <= 14: data.chain_5m('IBIT', d, e)
    print(d.date(), flush=True)

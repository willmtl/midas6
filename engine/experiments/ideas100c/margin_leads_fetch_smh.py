"""SMH 15:50 option chain (data.chain_day, every expiration <= 60 days) on each Friday session since 2020 (Thursday when the
Friday is a holiday), for the SMH weekly put lead (margin_leads.py). One ThetaData thread; write-once per day into
engine/.cache/chain_1550/SMH/days/ (shared store dir chain_1550)."""
import pandas as pd
from engine import data
b = data.bars('SMH', '2019-06-01', '2026-12-24'); d = pd.to_datetime(b.index).normalize()
s = pd.Series(d, d)
wk = s.groupby(s.dt.to_period('W-FRI')).max()                 # last session of each Friday-ending week
for x in wk[wk >= '2020-01-01']:
    df = data.chain_day('SMH', pd.Timestamp(x))
    print(x.date(), len(df), flush=True)

import time, pandas as pd
from engine import data
t=time.time(); c=data.chain_day('USO', pd.Timestamp('2023-03-03')); print(len(c), time.time()-t); print(c.head(3)); print(sorted(c.expiration.unique())[:6])

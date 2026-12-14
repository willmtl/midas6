from engine import data
import time
t=time.time(); df=data.open_interest("KO", 2021); print(df.shape, round(time.time()-t), df.head(3), df.dtypes, sep="\n")
c=data.chain_eod("KO", 2021); print("chain cached ok", c.shape)

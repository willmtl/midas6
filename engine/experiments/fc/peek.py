import engine.data as D, pandas as pd
c = D.chain_eod('AMD', 2023); print(c.columns.tolist(), len(c)); print(c.head(3).to_string())
for t in ('NVDA','TSM','ASML'):
    e = D.earnings(t); print(t, len(e)); print(e.tail(4).to_string())

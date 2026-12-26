import sys; sys.path.insert(0,'engine/experiments/ideas100')
from h import px
import pandas as pd, os
for t in ['AAPL','NVDA','TSLA']:
    d=px(t,None); print(t, d.index[0], d.loc['2019-06-03':'2019-06-04',['close','adj_close']].to_string())
print(os.listdir('engine/.cache/splits')[:10], len(os.listdir('engine/.cache/splits')))

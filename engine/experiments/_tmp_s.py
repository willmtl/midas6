import sys; sys.path.insert(0,'engine/experiments/ideas100'); from puts import *
import time
for tk, src in [('QQQ','chain_1550'),('SPY','chain_eod'),('IWM','chain_eod'),('SMH','chain_eod'),('GLD','chain_eod'),('TLT','chain_eod'),('IBIT','chain_1550'),('QQQ','chain_eod')]:
    t=time.time(); c=cycles(tk, src); print(tk, src, len(c), c.date.nunique(), round(time.time()-t)); wk(f'{tk} {src} 0.20d', pick(c))

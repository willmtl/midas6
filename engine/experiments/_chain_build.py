"""Build the _chain_common caches (QQQ, SPY).  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python engine/experiments/_chain_build.py"""
import time
from engine.experiments._chain_common import chain
for tk in ("QQQ", "SPY"):
    t = time.time(); C = chain(tk)
    print(tk, len(C), C.date.min(), C.date.max(), f"iv ok {C.iv.notna().mean():.3f}", f"{time.time()-t:.0f}s")
    print(C[(C.dte.between(6, 8)) & (C.delta.between(-.25, -.15))].groupby(C.date.dt.year).agg(n=("iv", "size"), iv=("iv", "median"), sp=("ask", lambda a: 0)))

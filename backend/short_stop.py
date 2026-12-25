"""Squeeze stop on short-sleeve event paths (logs 210-214: every short sleeve dies on its worst trades): cover at the close of the first
day the trade's cumulative P&L (on entry notional) is <= -X, 25 bp extra on that day, nothing after. Reads _<set>_events_<kind>.parquet,
writes _<set>stop<X per mille>_events_<kind>.parquet for sharpe3_round44b.py (SETS=atmstop200,...; STOPS=.1,.2,.3).
  deck-stack exec backend -- python short_stop.py"""
import pandas as pd
for s in ("atm", "rsplit", "regsho", "hifee"):
    for k in ("raw", "SPY-hedged"):
        ev = pd.read_parquet(f"_{s}_events_{k}.parquet")
        for x in [float(v) for v in __import__("os").environ.get("STOPS", ".1,.2,.3").split(",")]:
            out = {}
            for c in ev:
                r = ev[c].dropna().copy()
                hit = r.cumsum().le(-x)
                if hit.any():
                    d = hit.idxmax(); r = r[:d]; r.iloc[-1] -= .0025 if d != ev[c].dropna().index[-1] else 0
                out[c] = r
            pd.DataFrame(out).to_parquet(f"_{s}stop{round(x * 1000)}_events_{k}.parquet")

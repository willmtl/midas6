# shortcut: ThetaData key blocked 2026-12-24 (another terminal on the key, "Invalid session ID"); XBI 15:50 chains are cached
# except 2024-08-16..12-31. Missing chain days come back empty and are not written; that year file is built but not cached.
# Rerun without this wrapper once engine/experiments/smallcap/fetch_chains.py XBI:2024 finishes.
import runpy, sys, pandas as pd, engine.data as D
_c = D._cached
COLS = ["date", "expiration", "strike", "right", "bid", "ask"]
def cached(name, build, final=True):
    if (D.ROOT / f"{name}.parquet").exists() or not name.startswith("chain_1550/"):
        return _c(name, build, final)
    if "/days/" in name:
        return pd.DataFrame(columns=COLS)
    return _c(name, build, False)
D._cached = cached
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')

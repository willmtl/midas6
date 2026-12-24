# shortcut: EODHD quota hit (402) 2026-12-22; a missing cache key reuses the newest cached file with the same prefix
# (bars end at the last cached date, ~2026-12-19), on top of _run_cached's Theta year-file reuse
import runpy, sys, engine.data as D
_cached = D._cached
def frozen(name, build):
    if not (D.ROOT / f"{name}.parquet").exists():
        c = sorted((D.ROOT / name).parent.glob(name.rsplit('_', 1)[0].split('/')[-1] + '_*.parquet'))
        if c:
            name = str(c[-1].relative_to(D.ROOT))[:-8]
    return _cached(name, build)
D._cached = frozen
sys.argv = sys.argv[1:]
runpy.run_path('engine/experiments/_run_cached.py', run_name='__main__')

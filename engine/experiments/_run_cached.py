# shortcut: Theta auth down 2026-12-19; reuse newest cached running-year file instead of refetching
import runpy, sys, engine.data as D
def yk(kind, tk, year):
    c = sorted((D.ROOT / kind / tk).glob(f"{year}_*.parquet"))
    return f"{kind}/{tk}/{c[-1].stem}" if c else f"{kind}/{tk}/{year}"
D._year_key = yk
runpy.run_path(sys.argv[1], run_name='__main__')

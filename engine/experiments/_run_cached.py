# shortcut: Theta auth down 2026-12-19; reuse newest cached running-year file instead of refetching
import re, runpy, sys, pandas as pd, engine.data as D
def yk(kind, tk, year):
    c = sorted((D.ROOT / kind / tk).glob(f"{year}_*.parquet"))
    return f"{kind}/{tk}/{c[-1].stem}" if c else f"{kind}/{tk}/{year}"
D._year_key = yk
_c = D._cached
def cached(name, build, final=True):
    # shortcut: research reuses date-keyed files (bars end / today stamp) up to 7 days old instead of refetching daily (EODHD credits); live keeps exact keys
    m = re.fullmatch(r"(bars|splits|dividends|earnings|fred)/(.*_)(\d{4}-?\d{2}-?\d{2})", name)
    if final and m and not (D.ROOT / f"{name}.parquet").exists():
        ok = [p for p in (D.ROOT / m[1]).glob(f"{m[2]}*.parquet") if re.fullmatch(r"\d{4}-?\d{2}-?\d{2}", d := p.stem[len(m[2]):])
              and 0 <= (pd.Timestamp(m[3]) - pd.Timestamp(d)).days <= 7]
        if ok:
            return pd.read_parquet(max(ok))
    return _c(name, build, final)
D._cached = cached
runpy.run_path(sys.argv[1], run_name='__main__')

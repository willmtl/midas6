"""List 12 #23 data: first option listing date per root, and the first two weeks of EOD chains after it (ThetaData).
Listing date = first quote date of the root's earliest expiration (option_list_dates); kept: earliest expiration 2020-03..2026-09,
plain roots (letters only) with daily bars on disk. Writes engine/.cache/new_listings/roots.parquet (root, first_exp, listed)
and engine/.cache/new_listings/eod/<root>.parquet (listing day .. +20 calendar days, all expirations <= 70 DTE) for a seeded
sample of up to 100 roots per listing year.
  deck-stack exec backend -- timeout 7000 env THREADS=1 PYTHONPATH=/app python -u engine/experiments/list12/new_listing_fetch.py"""
import datetime as dt
import pandas as pd
import engine.data as D

OUT = D.ROOT / 'new_listings'
(OUT / 'eod').mkdir(parents=True, exist_ok=True)
have = {p.name.split('_')[0] for p in (D.ROOT / 'bars').iterdir()}


def roots():
    f = OUT / 'roots.parquet'
    if f.exists():
        return pd.read_parquet(f)
    sy = [s for s in D._theta_call(lambda c: c.option_list_symbols(), 'symbols').to_pandas().iloc[:, 0] if s.isalpha() and s in have]
    print(f'{len(sy)} plain roots with bars on disk', flush=True)
    ex = []
    for i in range(0, len(sy), 200):
        e = D._theta_call(lambda c: c.option_list_expirations(sy[i:i + 200]), f'exp {i}')
        if e is not None:
            ex.append(e.to_pandas())
    ex = pd.concat(ex); ex['expiration'] = pd.to_datetime(ex.expiration)
    first = ex.groupby('symbol').expiration.min()
    first = first[(first >= '2020-03-01') & (first <= '2026-09-30')]
    print(f'{len(first)} roots whose earliest expiration is 2020-03..2026-09', flush=True)
    rows = []
    for s, e in first.items():
        d = D._theta_call(lambda c: c.option_list_dates('quote', s, e.date()), f'dates {s}')
        if d is not None and len(d):
            rows.append((s, e, pd.to_datetime(d.to_pandas().iloc[:, -1]).min()))
    R = pd.DataFrame(rows, columns=['root', 'first_exp', 'listed'])
    R.to_parquet(f)
    return R


def chains(R):
    for k, (s, listed) in enumerate(zip(R.root, R.listed)):
        f = OUT / 'eod' / f'{s}.parquet'
        if f.exists():
            continue
        a = listed.date(); b = min(a + dt.timedelta(days=20), D._today() - dt.timedelta(days=1))
        df = D._theta_call(lambda c: D._chain_frame(c.option_history_eod(symbol=s, expiration='*', max_dte=70, start_date=a, end_date=b)),
                           f'eod {s} {a}')
        (df if df is not None else pd.DataFrame()).to_parquet(f)
        if k % 50 == 0:
            print(k, s, a, 0 if df is None else len(df), flush=True)


if __name__ == '__main__':
    R = roots()
    print(R.listed.dt.year.value_counts().sort_index().to_dict(), flush=True)
    chains(R.groupby(R.listed.dt.year, group_keys=False).apply(lambda g: g.sample(min(len(g), 100), random_state=0)))   # shortcut: 100 roots per listing year (fetch time), all if the full set is wanted
    print('done', flush=True)

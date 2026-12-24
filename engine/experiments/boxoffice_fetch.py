"""Box Office Mojo weekend charts 2000.. -> engine/.cache/boxoffice/{weekends,films}.parquet.
weekends: one row per weekend (Friday date, overall gross, long weekend). films: every film on every weekend chart.
Raw pages are cached as gzip HTML, so a rerun only fetches what is missing (current year always refetched).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/boxoffice_fetch.py"""
import gzip
import io
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd

DIR = Path('engine/.cache/boxoffice')
(DIR / 'html').mkdir(parents=True, exist_ok=True)
NOW = date.today().year


def page(path, fresh=False):
    f = DIR / 'html' / (path.strip('/').replace('/', '_') + '.html.gz')
    if f.exists() and not fresh:
        return gzip.decompress(f.read_bytes()).decode()
    for i in range(8):   # Mojo answers 503 after a few hundred quick pages: one thread, a pause, long backoff
        try:
            time.sleep(2)
            req = urllib.request.Request('https://www.boxofficemojo.com' + path, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req, timeout=30).read().decode()
            f.write_bytes(gzip.compress(html.encode()))
            return html
        except Exception:
            time.sleep(60 * (i + 1))
    raise RuntimeError(path)


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(r'[$,]', '', regex=True), errors='coerce')


wk = []
for y in range(2000, NOW + 1):
    t = pd.read_html(io.StringIO(page(f'/weekend/by-year/{y}/', fresh=y == NOW)))[0]
    t['year'] = y
    wk.append(t)
W = pd.concat(wk)
W = W[pd.to_numeric(W['Week'], errors='coerce').notna()]
W['week'] = W['Week'].astype(int)
# 'Dec 29-31', 'Dec 30-Jan 1': first day is the Friday; a week-1 weekend can start in December of the year before
start = W['Dates'].str.extract(r'^([A-Za-z]{3}) (\d+)')
W['friday'] = pd.to_datetime(start[0] + ' ' + start[1] + ' ' + W['year'].astype(str), format='%b %d %Y')
W.loc[(W['week'] == 1) & (W['friday'].dt.month == 12), 'friday'] -= pd.DateOffset(years=1)
W['overall'] = num(W['Overall Gross'])
W['top10'] = num(W['Top 10 Gross'])
W = W[['year', 'week', 'friday', 'overall', 'top10', 'Long Weekend']].rename(columns={'Long Weekend': 'long'})
W = W[W['friday'] < pd.Timestamp(date.today()) - pd.Timedelta(days=3)].drop_duplicates(['year', 'week'])


def films(r):
    t = pd.read_html(io.StringIO(page(f'/weekend/{r.year}W{r.week:02d}/')))[0]
    t['year'], t['week'] = r.year, r.week
    return t


with ThreadPoolExecutor(1) as ex:
    F = pd.concat(ex.map(films, W.itertuples()))
F = F.rename(columns={'Release': 'film', 'Distributor': 'distributor', 'Weeks': 'weeks', 'Theaters': 'theaters',
                      'Rank': 'rank', 'New This Week': 'new'})
F['gross'], F['total'] = num(F['Gross']), num(F['Total Gross'])
F['theaters'], F['weeks'], F['rank'] = num(F['theaters']), num(F['weeks']), num(F['rank'])
F['new'] = F['new'].astype(str).str.lower() == 'true'
F = F[['year', 'week', 'rank', 'film', 'distributor', 'gross', 'theaters', 'total', 'weeks', 'new']]
W.to_parquet(DIR / 'weekends.parquet')
F.to_parquet(DIR / 'films.parquet')
print(len(W), 'weekends', W['friday'].min(), W['friday'].max(), '|', len(F), 'film rows')
print(F[F['weeks'] == 1].groupby('distributor')['gross'].agg(['count', 'sum']).sort_values('sum').tail(40))

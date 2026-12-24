"""CFTC Commitments of Traders positioning in equity-index futures (Wang 2003, JFM "Investor sentiment, market timing,
and futures returns"; Briese "The Commitments of Traders Bible" COT index): large speculators' positioning is a
contrarian or continuation signal for the index. Traders in Financial Futures reports 2010-2026 (CFTC
fut_fin_txt_YYYY.zip, curl'd into engine/.cache/cot), E-mini S&P 500 (13874A) -> SPY and E-mini Nasdaq-100 (209742)
-> QQQ. For each group (dealers, asset managers, leveraged funds, non-reportables): net long / open interest, as a
z-score against its trailing 52 weeks and as a 3-year percentile (COT index). Positions are as of Tuesday, released
Friday 15:30 (signals use positions from 2010; returns only from 2016-12, where the bars start); the signal is used from the next Monday close. Slope t of the next 1 / 4-week return (4w overlapping: t / sqrt(4)) on the signal
[all | <=2021 | 2022+], and a book long when the COT index is below 20 (contrarian) or above 80, else cash, weekly.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/cot_positioning.py"""
import glob
import zipfile
import numpy as np
import pandas as pd
from engine import data

d = pd.concat(pd.read_csv(zipfile.ZipFile(f).open(zipfile.ZipFile(f).namelist()[0]), low_memory=False)
              for f in sorted(glob.glob('engine/.cache/cot/f*.zip')))
d['date'] = pd.to_datetime(d.As_of_Date_In_Form_YYMMDD.astype(int).astype(str).str.zfill(6), format='%y%m%d')   # report-date column name changes across years
GROUPS = {'dealers': 'Dealer', 'asset managers': 'Asset_Mgr', 'leveraged funds': 'Lev_Money', 'non-reportables': 'NonRept'}


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(x):   # 5-session blocks: 252 / 5 = 50.4 a year
    def one(s):
        return f"CAGR {((1 + s).prod() ** (50.4 / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * 50.4 ** .5:.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for code, tk in (('13874A', 'SPY'), ('209742', 'QQQ')):
    f = d[d.CFTC_Contract_Market_Code.astype(str).str.strip() == code].drop_duplicates('date').set_index('date').sort_index()
    px = data.bars(tk, '2010-01-01').adj_close   # Polygon daily bars start 2016-12
    mon = (f.index + pd.Timedelta(days=6)).map(lambda t: px.index[px.index.searchsorted(t)] if px.index[0] <= t <= px.index[-1] else pd.NaT)
    p0 = px.reindex(mon).values
    fw = {h: pd.Series([px.iloc[px.index.get_loc(t) + 5 * h] if pd.notna(t) and px.index.get_loc(t) + 5 * h < len(px) else np.nan for t in mon],
                       f.index) / p0 - 1 for h in (1, 4)}
    print(f"\n{tk} ({code}) {f.index[0]:%Y-%m}..{f.index[-1]:%Y-%m} weeks {len(f)}  buy-and-hold weekly {show(fw[1].dropna())}")
    for lab, g in GROUPS.items():
        net = (f[f'{g}_Positions_Long_All'] - f[f'{g}_Positions_Short_All']) / f.Open_Interest_All
        z = (net - net.rolling(52).mean()) / net.rolling(52).std()
        ci = net.rolling(156).apply(lambda w: (w[-1] >= w).mean() * 100, raw=True)
        out = []
        for h in (1, 4):
            x = pd.DataFrame({'x': z, 'y': fw[h]}).dropna()
            out.append(f"z->{h}w t " + ' | '.join(f"{tstat(s.x, s.y) / h ** .5:+.1f}" for s in (x, x[:'2021'], x['2022':])))   # overlapping h-week windows: t / sqrt(h) (rough)
        print(f"  {lab:16s} net/OI {net.mean():+.2f}  " + '   '.join(out))
        for bl, on in (('COT index < 20', ci < 20), ('COT index > 80', ci > 80)):
            r = fw[1].where(on, 0)[ci.notna()].dropna()
            print(f"    {bl} in {on[ci.notna()].mean():3.0%}  {show(r)}")

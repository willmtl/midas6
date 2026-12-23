"""Treasury month-end index extension: long TLT / IEF over the last k trading days of each month (index funds lengthen
duration at the month's end), in cash otherwise. 2 bp a side. Excess over bills (BIL); stack 2019+."""
import pandas as pd, yfinance as yf
C = yf.download(['TLT', 'IEF', 'BIL'], start='2007-06-01', progress=False, auto_adjust=True)['Close']; R = C.pct_change()
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
st = E - R['BIL'].reindex(E.index).fillna(0)
d = R.index.to_series(); m = d.dt.to_period('M'); left = d.groupby(m).transform(lambda x: len(x) - 1 - pd.Series(range(len(x)), x.index))
sh = lambda x: x.mean() / x.std() * 252 ** .5
for a in ('TLT', 'IEF'):
    for k in (1, 3, 5):
        on = (left < k).astype(float)                       # held on the day's return when one of the month's last k days
        z = (on * (R[a] - R['BIL']) - 2e-4 * on.diff().abs()).dropna()
        s = z.reindex(st.index).fillna(0); y = z.resample('YE').sum()
        print(f"{a} last {k}: ex 2008+ {sh(z):5.2f} pre-2020 {sh(z[:'2019']):5.2f} IS {sh(z['2020':'2023']):5.2f} OOS {sh(z['2024':]):5.2f}"
              f" %/yr {z.mean()*252*100:5.2f} corr {s.corr(st):5.2f} neg yrs {(y < 0).sum()}/{len(y)} | stack+1x {sh(st + s):.2f} IS {sh((st + s)[:'2023']):.2f} OOS {sh((st + s)['2024':]):.2f}")

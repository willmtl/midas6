"""research: worst drawdown episodes of a saved equity csv (argv[1]) with QQQ over the same window"""
import sys, pandas as pd, yfinance as yf
e = pd.read_csv(sys.argv[1], index_col=0, parse_dates=True).iloc[:, 0]
q = yf.download("QQQ", start=str(e.index[0].date()), progress=False, auto_adjust=True).Close.squeeze().reindex(e.index).ffill()
d = e / e.cummax() - 1
for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 6):
    t = d.idxmin(); p = e[:t].idxmax(); up = e[t:] >= e[p]; end = up.idxmax() if up.any() else e.index[-1]
    print(f"DD {d[t]:5.0%}  peak {p.date()}  trough {t.date()}  recovered {end.date()}  QQQ {q[t] / q[p] - 1:+4.0%}")
    d[p:end] = 0

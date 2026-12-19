"""Which stocks do best in the 1-2 months after a day when QQQ is weak (below its 200d average, or 10%+ off its high)?
Days inside one weak spell share an outcome, so each spell (>= 20 days, 1999+) counts once: average the stock's
forward return over the spell's days, then compare spells. Forward return: next open to the close 21 or 42 days later.
Same 68 large caps (today's survivors). No costs.
Run: deck-stack exec backend -- python qqq_weak_who.py
"""
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
fwd = lambda t, k: (px[t].Close.reindex(q.index).shift(-k) / px[t].Open.reindex(q.index).shift(-1) - 1) * 100
weak = {"QQQ below 200d": q < q.rolling(200).mean(),
        "QQQ 10%+ off its 252d high": q / q.rolling(252, min_periods=1).max() - 1 <= -.1}

for lab, m in weak.items():
    m = m & (q.index >= "1999-01-01")
    sp = (m != m.shift()).cumsum()[m]
    sp = sp[sp.map(sp.value_counts()) >= 20]  # spells of 20+ days
    print(f"\n{lab}: {sp.nunique()} spells, {len(sp)} days. Starts: " + " ".join(sorted({str(sp[sp == s].index[0].date())[:7] for s in sp.unique()})))
    qx = {k: fwd("QQQ", k)[sp.index].groupby(sp).mean() for k in (21, 42)}
    rows = []
    for t in ST + ["QQQ"]:
        f = {k: fwd(t, k) for k in (21, 42)}
        e = {k: f[k][sp.index].groupby(sp).mean().dropna() for k in (21, 42)}
        if len(e[42]) >= 5:
            ex = e[42] - qx[42][e[42].index]
            rows.append((t, len(e[42]), e[21].mean(), e[42].mean(), e[42].median(), (e[42] > 0).mean() * 100,
                         ex.mean(), (ex > 0).mean() * 100, f[42]["1999":].mean()))
    r = pd.DataFrame(rows, columns=["t", "spells", "21d%", "42d%", "42d med", "42d up%", "42d vs QQQ", "beat QQQ%", "42d all days"])
    r = r.set_index("t").sort_values("42d%", ascending=False).round(1)
    r["rank"] = range(1, len(r) + 1)
    print(pd.concat([r.head(15), r.loc[["MSFT", "QQQ"]], r.tail(5)]).to_string())

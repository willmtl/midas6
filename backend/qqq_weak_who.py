"""Which stocks do best in the 1-2 months after a day when QQQ is weak (below its 200d average, or 10%+ off its high)?
Days inside one weak spell share an outcome, so each spell (>= 20 days, 1999+) counts once: average the stock's
forward return over the spell's days, then compare spells. Forward return: next open to the close 21 or 42 days later.
Same 68 large caps (today's survivors). No costs.
Run: deck-stack exec backend -- python qqq_weak_who.py
"""
import numpy as np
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

# beta-adjusted: stock 42d return minus beta x QQQ 42d return; beta from the prior 252 days (known at entry).
# 'extra' = spell alpha minus the stock's alpha on all days (survivors have alpha everywhere; is it bigger in weak spells?)
r = {t: px[t].Close.reindex(q.index).pct_change() for t in ST}
rq, qf = q.pct_change(), fwd("QQQ", 42)
qo = px["QQQ"].Open.reindex(q.index).shift(-1)
# best alpha days 30-45 (hindsight): max over k of stock high k / next open - beta x QQQ close k / next open
hi = lambda t, b: pd.concat([(px[t].High.reindex(q.index).shift(-k) / px[t].Open.reindex(q.index).shift(-1)
                              - b * q.shift(-k) / qo - 1 + b) * 100 for k in range(30, 46)], axis=1).max(axis=1, skipna=False)
for lab, m in weak.items():
    sp = (m != m.shift()).cumsum()[m & (q.index >= "1999-01-01")]
    sp = sp[sp.groupby(sp).transform("size") >= 20]
    rows = []
    for t in ST:
        b = r[t].rolling(252).cov(rq) / rq.rolling(252).var()
        a = fwd(t, 42) - b * qf
        e = a[sp.index].groupby(sp).mean().dropna()
        bh = hi(t, b)[sp.index].groupby(sp).mean().dropna()
        if len(e) >= 5:
            h = len(e) // 2
            rows.append((t, len(e), b[sp.index].mean(), e.mean(), (e > 0).mean() * 100, e.mean() / e.std() * len(e) ** .5,
                         e.iloc[:h].mean(), e.iloc[h:].mean(), e.mean() - a.loc["1999":].mean(),
                         bh.mean(), bh.mean() / bh.std() * len(bh) ** .5, bh.mean() - hi(t, b).loc["1999":].mean()))
    R = pd.DataFrame(rows, columns=["t", "spells", "beta", "alpha42%", "alpha>0%", "t_stat", "1st half", "2nd half", "extra vs all days",
                                   "best30-45%", "best t", "best extra"]).set_index("t")
    R = R.sort_values("t_stat", ascending=False)
    print(f"\n{lab}: beta-adjusted 42d alpha per spell, top and bottom 12 by t-stat; MSFT")
    print(pd.concat([R.head(12), R.tail(12), R.loc[["MSFT"]]]).round(2).to_string())
    print(f"  stocks with t > 2: {(R.t_stat > 2).sum()} of {len(R)} (chance about {len(R) * .023:.1f}); "
          f"same sign both halves among |t| > 1.5: {(np.sign(R['1st half']) == np.sign(R['2nd half']))[R.t_stat.abs() > 1.5].mean() * 100:.0f}%")

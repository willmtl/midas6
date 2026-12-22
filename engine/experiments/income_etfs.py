"""Option-income ETFs held vs their underlying, dividends reinvested on the ex-date. Each pair is measured over the
ETF's own life (from its first bar), then everyone again on the wheel window (2020-03-02+, based at the 2020-02-28 close) where data allows.
Total return from the split-adjusted close plus the cash dividend rescaled by adj_close/close (YieldMax reverse splits).
Price-only CAGR shows NAV erosion: what is left if every distribution is spent.
  deck-stack exec backend -- python -m engine.experiments.income_etfs"""
import pandas as pd
from engine import data
from engine.experiments.wheel import stats
from engine.run import OUT

PAIRS = {"QYLD": "QQQ", "JEPQ": "QQQ", "QQQI": "QQQ", "XYLD": "SPY", "JEPI": "SPY", "SPYI": "SPY",
         "RYLD": "IWM", "TSLY": "TSLA", "NVDY": "NVDA", "CONY": "COIN", "MSTY": "MSTR"}


def total_return(tk, start="2013-01-01"):
    b = data.bars(tk, start)
    d = data.dividends(tk)
    if len(d):   # an ex-date that is not one of the bars' sessions (holiday-dated record, missing bar) counts on the next session
        ex = pd.to_datetime(d.ex_dividend_date)
        pos = b.index.searchsorted(ex)
        ok = (ex >= b.index[0]).to_numpy() & (pos < len(b))
        div = d.cash_amount[ok].groupby(b.index[pos[ok]]).sum().reindex(b.index, fill_value=0)
    else:
        div = 0
    r = (b.adj_close + div * b.adj_close / b.close) / b.adj_close.shift() - 1
    tr, px = (1 + r.fillna(0)).cumprod(), b.adj_close / b.adj_close.iloc[0]
    yld = (div * b.adj_close / b.close).rolling(252, min_periods=1).sum().iloc[-1] / b.adj_close.iloc[-1] if len(d) else 0
    return tr, px, yld


def row(tk, tr, px, yld):
    s = stats(tr)
    return dict(ticker=tk, start=f"{tr.index[0]:%Y-%m}", cagr=s["cagr"], price_cagr=(px.iloc[-1] / px.iloc[0]) ** (252 / (len(px) - 1)) - 1,
                sharpe=s["sharpe"], max_dd=s["max_dd"], ttm_yield=yld)


if __name__ == "__main__":
    series = {tk: total_return(tk) for tk in {*PAIRS, *PAIRS.values()}}
    rows = []
    for etf, und in PAIRS.items():
        tr, px, y = series[etf]
        t0 = tr.index[0]
        rows += [row(etf, tr, px, y) | {"pair": etf},
                 row(und, *(s[t0:] for s in series[und][:2]), series[und][2]) | {"pair": etf}]
    own = pd.DataFrame(rows)
    w = pd.DataFrame([row(tk, tr["2020-02-28":], px["2020-02-28":], y) for tk, (tr, px, y) in series.items()
                      if tr.index[0] <= pd.Timestamp("2020-02-28")]).sort_values("cagr", ascending=False)
    pct = {c: "{:.1%}".format for c in ("cagr", "price_cagr", "max_dd", "ttm_yield")} | {"sharpe": "{:.2f}".format}
    print("Own life (ETF row, then its underlying over the same dates):\n", own.to_string(index=False, formatters=pct))
    print("\nWheel window 2020-03-02+:\n", w.to_string(index=False, formatters=pct))
    (OUT / "income_etfs").mkdir(parents=True, exist_ok=True)
    own.to_csv(OUT / "income_etfs" / "own_life.csv", index=False); w.to_csv(OUT / "income_etfs" / "wheel_window.csv", index=False)

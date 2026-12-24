"""Lazy portfolios (video 7m3BJB_qaKw: SPY/VBR/TLT/SHY/GLD 2004-11..2026, rebalanced each January; claimed CAGR SPY 10.57%,
$10k -> SPY $91.5k, 60/40 $56.4k, Golden Butterfly $50.5k, Permanent $44.3k, All Weather $42.6k; Golden Butterfly best Sharpe
0.43 (rf 4%) and ulcer 4.4; 2022: 60/40 -23.3%, All Weather -18.6%, GB -12.6%). Total return: split-adjusted close plus
cash dividends on the ex-date (Polygon), yearly
rebalance on the first January session, no costs. Tails: halves, w/o best 5% months, worst year, max DD.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/lazy_portfolios.py"""
import numpy as np
import pandas as pd
from engine import data

MIX = {"SPY": {"SPY": 1}, "60/40": {"SPY": .6, "TLT": .4}, "All Weather": {"SPY": .3, "TLT": .4, "SHY": .15, "GLD": .15},
       "Permanent": {"SPY": .25, "TLT": .25, "SHY": .25, "GLD": .25},
       "Golden Butterfly": {"SPY": .2, "VBR": .2, "TLT": .2, "SHY": .2, "GLD": .2}}


def total_return(tk):
    b = data.bars(tk, "2004-11-18")
    f = b.adj_close / b.close
    dv = data.dividends(tk).groupby("ex_dividend_date").cash_amount.sum()
    dv.index = pd.to_datetime(dv.index)
    return (b.adj_close + dv.reindex(b.index).fillna(0) * f) / b.adj_close.shift() - 1


def run(r, w):
    r = r[list(w)].fillna(0)
    v, out, h = 1.0, [], None
    for (y, g) in r.groupby(r.index.year):
        h = pd.Series(w) * v   # rebalance at the first session of the year
        for d, x in g.iterrows():
            h = h * (1 + x[h.index])
            out.append((d, h.sum()))
        v = h.sum()
    return pd.Series(dict(out))


def stats(eq, label):
    m = eq.resample("ME").last().pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    k = max(1, len(m) // 20)
    cut = (1 + m.sort_values().iloc[:-k]).prod() ** (12 / len(m)) - 1
    dd = eq / eq.cummax() - 1
    yr = eq.resample("YE").last().pct_change().dropna()
    return (f"  {label:<18} CAGR {((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100:+5.2f}% end ${eq.iloc[-1] / eq.iloc[0] * 1e4:7.0f} "
            f"vol {m.std() * np.sqrt(12) * 100:4.1f}% Sharpe(rf 0) {m.mean() / m.std() * np.sqrt(12):.2f} maxDD {dd.min() * 100:5.1f}% "
            f"ulcer {np.sqrt((dd ** 2).mean()) * 100:4.1f} w/o best 5% months {cut * 100:+5.2f}% worst yr {yr.min() * 100:+5.1f}%")


if __name__ == "__main__":
    px = pd.DataFrame({t: total_return(t) for t in ("SPY", "VBR", "TLT", "SHY", "GLD")}).iloc[1:].dropna()
    px = px[px.index <= "2026-11-30"]
    lines = [__doc__.split("\n")[0], f"sessions {px.index[0]:%Y-%m-%d}..{px.index[-1]:%Y-%m-%d} ({len(px)})", ""]
    eqs = {k: run(px, w) for k, w in MIX.items()}
    for era, lo, hi in (("all", "2004", "2027"), ("2004-15", "2004", "2016"), ("2016-26", "2016", "2027")):
        lines.append(era)
        lines += [stats(e[(e.index >= lo) & (e.index < hi)], k) for k, e in eqs.items()]
    yr = pd.DataFrame({k: e.resample("YE").last() for k, e in eqs.items()})
    yr = pd.concat([pd.DataFrame({k: [1.0] for k in eqs}, index=[px.index[0]]), yr]).pct_change().dropna() * 100
    yr.index = yr.index.year
    lines += ["", "calendar years (%)", yr.round(1).to_string()]
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/lazy_portfolios.txt", "w").write(txt + "\n")

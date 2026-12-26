"""Performance metrics and P&L attribution from an equity curve + ledger (spec §20)."""
import numpy as np
import pandas as pd

ANN = 252


def stats(equity, bench=None, rf=None):
    """equity/bench: daily value series; rf: annual rate series (decimal) aligned to equity."""
    r = equity.pct_change(fill_method=None).dropna()
    rf_d = (rf.reindex(r.index).fillna(0) / ANN) if rf is not None else 0.0
    ex = r - rf_d
    yrs = (equity.index[-1] - equity.index[0]).days / 365.25
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan
    dd = (equity / equity.cummax() - 1).min()
    down = ex[ex < 0]
    out = dict(cagr=cagr, total=equity.iloc[-1] / equity.iloc[0] - 1, vol=r.std() * np.sqrt(ANN), max_dd=dd,
               sharpe=ex.mean() / ex.std() * np.sqrt(ANN) if ex.std() else np.nan,
               sortino=ex.mean() / np.sqrt((down ** 2).sum() / len(ex)) * np.sqrt(ANN) if len(down) else np.nan,
               calmar=cagr / -dd if dd < 0 else np.nan)
    if bench is not None:
        # Match both endpoints before differencing. Missing closes invalidate adjacent returns.
        rb = bench.reindex(equity.index).pct_change(fill_method=None).reindex(r.index).dropna()
        rr = r.reindex(rb.index)
        xs, xb = ex.reindex(rb.index), rb - (rf_d.reindex(rb.index) if rf is not None else 0.0)  # CAPM on excess
        beta = xs.cov(xb) / xb.var() if len(xb) >= 2 and xb.var() > 0 else np.nan
        out.update(beta=beta, alpha=(xs.mean() - beta * xb.mean()) * ANN,
                   up_capture=rr[rb > 0].mean() / rb[rb > 0].mean(),
                   down_capture=rr[rb < 0].mean() / rb[rb < 0].mean())
    return out


def total_return(adj, close, divs):
    """Total-return index (base adj.iloc[0]): split-adjusted closes plus cash dividends {ex-session: per share}
    reinvested at the ex-date close. r_t = adj_t / adj_{t-1} - 1 + div_t / close_{t-1} (raw close: the dividend's
    share basis). A benchmark for equity curves that are paid dividends (a price-only one books them as alpha)."""
    d = pd.Series(divs, dtype=float)
    d = d.groupby(level=0).sum().reindex(adj.index).fillna(0.0) if len(d) else pd.Series(0.0, adj.index)
    r = adj.pct_change(fill_method=None) + d / close.shift()
    return adj.iloc[0] * (1 + r.fillna(0.0)).cumprod()


def attribution(ledger, equity):
    """Realized P&L by source, plus open (unrealized) remainder so the parts sum to total P&L."""
    if ledger.empty:
        return {}
    L = ledger.reindex(columns=ledger.columns.union(["realized", "stock_realized"])).fillna(
        {"realized": 0.0, "stock_realized": 0.0})
    k = L["kind"]
    opt = k.str.match(r"(buyback|expire|assign)_")
    a = dict(stock=L.loc[k.isin(["sell", "liquidate"]), "realized"].sum() + L["stock_realized"].sum(),
             puts=L.loc[opt & k.str.endswith("P"), "realized"].sum(),
             calls=L.loc[opt & k.str.endswith("C"), "realized"].sum(),
             dividends=L.loc[k == "dividend", "amount"].sum(),
             interest=L.loc[k == "interest", "amount"].sum(),
             costs=L.loc[k == "fee", "amount"].sum())
    a["unrealized"] = (equity.iloc[-1] - equity.iloc[0]) - sum(a.values())
    return a


def dsr(r, n_trials):
    """Deflated Sharpe (Bailey & Lopez de Prado 2014) of per-period returns r after n_trials tries. Null: trial Sharpes are noise
    (variance 1/T). Returns (hurdle Sharpe per period, probability the true Sharpe beats it)."""
    from statistics import NormalDist
    nd, r = NormalDist(), np.asarray(r, float)
    T, s = len(r), r.mean() / r.std()
    z = (r - r.mean()) / r.std(); g3, g4 = (z ** 3).mean(), (z ** 4).mean()
    g = .5772156649
    s0 = T ** -.5 * ((1 - g) * nd.inv_cdf(1 - 1 / n_trials) + g * nd.inv_cdf(1 - 1 / (n_trials * np.e))) if n_trials > 1 else 0.
    return s0, nd.cdf((s - s0) * (T - 1) ** .5 / (1 - g3 * s + (g4 - 1) / 4 * s * s) ** .5)

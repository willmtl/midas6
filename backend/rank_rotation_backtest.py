"""
Ranked rotation: every month-end hold the top N eligible names by a score, equal weight, until the next month-end.
  dd      : the DD Fast/Slow asset DD score (dd_fastslow_backtest, user's settings) — does the indicator rank?
  mom     : 12-1 momentum (close 21 bars ago / close 252 bars ago - 1)
  mom+mkt : mom, but all cash (0%) while SPY closes below its 200-day SMA at the rebalance
Benchmarks: SPY, and equal weight of every eligible name (what a random pick earns).
Eligible at the rebalance: price >= 3, 20d $vol >= 5e6, traded within the last 5 days, 273+ bars of history.
Costs: COST_BPS per side on the traded fraction. A delisted name is carried at its last close to the next rebalance.

Run:  deck-stack exec backend -- python -u rank_rotation_backtest.py
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles
from dd_fastslow_backtest import dd_score, ASSET_DD

START = pd.Timestamp(os.environ.get("START_DATE", "2016-01-01"))
TOP_N = int(os.environ.get("TOP_N", "10"))
COST_BPS = float(os.environ.get("COST_BPS", "10"))
MIN_PRICE, MIN_DVOL, MIN_BARS = 3.0, 5e6, 273


def stats(r):
    """r: daily return series -> CAGR, vol, Sharpe (rf 0), max drawdown, total."""
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    return dict(total=(eq.iloc[-1] - 1) * 100, cagr=(eq.iloc[-1] ** (1 / yrs) - 1) * 100,
                vol=r.std() * np.sqrt(252) * 100, sharpe=r.mean() / r.std() * np.sqrt(252),
                maxdd=(eq / eq.cummax() - 1).min() * 100)


def main():
    tks = build_universe()
    print(f"loading candles: {len(tks)} names + SPY ...", flush=True)
    cds = load_candles(tks + ["SPY"])
    spy = cds.pop("SPY")["Close"]
    cal = spy.index
    close, score, mom, elig = {}, {}, {}, {}
    for tk, df in cds.items():
        df = df[df["Close"] > 0]
        if len(df) < MIN_BARS:
            continue
        c = df["Close"]
        live = pd.Series(df.index, index=df.index).reindex(cal, method="ffill")
        close[tk] = c.reindex(cal).ffill()                     # delisted -> carried at the last close
        score[tk] = dd_score(c, *ASSET_DD).reindex(cal)
        mom[tk] = (c.shift(21) / c.shift(252) - 1).reindex(cal)
        dvol = (c * df["Volume"]).rolling(20).mean().reindex(cal)
        nbars = pd.Series(np.arange(1, len(c) + 1), index=c.index).reindex(cal, method="ffill")
        elig[tk] = ((close[tk] >= MIN_PRICE) & (dvol >= MIN_DVOL) & (nbars >= MIN_BARS)
                    & ((cal.to_series() - live).dt.days <= 5))
    C, S, M, E = (pd.DataFrame(x) for x in (close, score, mom, elig))
    E = E.fillna(False).astype(bool)
    spy_ok = spy >= spy.rolling(200).mean()

    me = cal[cal >= START].to_series().groupby(cal[cal >= START].to_period("M")).last().tolist()
    days = cal[(cal > me[0]) & (cal <= me[-1])]
    books = {"dd": S, "mom": M, "mom+mkt": M, "equal-weight all": None}
    out = {}
    for name, rank in books.items():
        rets, prev, turns = [], pd.Series(dtype=float), []
        for t0, t1 in zip(me[:-1], me[1:]):
            ok = E.loc[t0]
            if name == "equal-weight all":
                pick = ok[ok].index
            elif name == "mom+mkt" and not spy_ok[t0]:
                pick = pd.Index([])
            else:
                pick = rank.loc[t0][ok].dropna().nlargest(TOP_N).index
            w = pd.Series(1.0 / len(pick), index=pick) if len(pick) else pd.Series(dtype=float)
            turn = w.sub(prev, fill_value=0).abs().sum()     # prev = drifted weights from last period
            turns.append(turn)
            seg = C.loc[t0:t1, pick]
            path = (seg / seg.iloc[0]).mul(w, axis=1).sum(axis=1) if len(pick) else pd.Series(1.0, index=seg.index)
            if not len(pick):
                path[:] = 1.0
            r = path.pct_change().iloc[1:]
            r.iloc[0] -= turn * COST_BPS / 1e4
            rets.append(r)
            prev = (seg.iloc[-1] / seg.iloc[0] * w) / path.iloc[-1] if len(pick) else pd.Series(dtype=float)
        out[name] = (pd.concat(rets), np.mean(turns))
    out["SPY"] = (spy.pct_change().loc[days], 0.0)

    print(f"\n{me[0].date()}..{me[-1].date()}  monthly, top {TOP_N}, cost {COST_BPS:.0f} bps/side")
    print(f"{'book':<18}{'total%':>9}{'CAGR%':>7}{'vol%':>6}{'Sharpe':>7}{'maxDD%':>8}{'turnover/mo':>12}")
    for name, (r, tv) in out.items():
        s = stats(r)
        print(f"{name:<18}{s['total']:>+9.0f}{s['cagr']:>+7.1f}{s['vol']:>6.0f}{s['sharpe']:>7.2f}"
              f"{s['maxdd']:>+8.1f}{tv * 100:>11.0f}%")
    yr = pd.DataFrame({k: (1 + v[0]).groupby(v[0].index.year).prod() - 1 for k, v in out.items()}) * 100
    print("\ncalendar-year %:\n" + yr.round(0).to_string())


if __name__ == "__main__":
    main()

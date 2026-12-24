"""Sell ~1-year puts (LEAPS) on point-in-time top-10 market-cap names in a drawdown.
Signal at d's close (adj close >= `dd` below its 252-session high, name in the top 10 that day); sell the put at
the next session's bid, expiry nearest 365 DTE, strike by delta. Exit at expiry (intrinsic on the raw close) or
buy back at the ask once it is worth <= `tp` of the credit. One open put per name. Portfolio: `slots` equal
slots, each cash-secured (strike*100*n <= equity/slots at entry); cash earns T-bills; marked at the ask.
Benchmarks: the same signals buying shares for 252 sessions, QQQ buy-hold.
  deck-stack exec backend -- python -m engine.experiments.leaps_dip"""
import os
import json, types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.config import Config

def load_top(n):
    """Point-in-time top-n by market cap ({session: [tickers]}, from top_pit.py) and every name in it with listed options."""
    top = {pd.Timestamp(k): [t.replace("-", ".") for t in v] for k, v in json.load(open(data.ROOT / f"top{n}_pit.json")).items()}
    return top, sorted({t for v in top.values() for t in v} - {"ANT", "SPCX", "SKHY"})   # no listed options in the data


TOP, NAMES = load_top(10)
COSTS = Config().costs
rate = (data.fred("DTB3").shift(1) / 100)                            # FRED lag 1: d's print lands after d's close
START = pd.Timestamp("2020-01-02")


def in_top(tk):
    s = pd.Series({d: tk in v for d, v in TOP.items()}).sort_index()
    return lambda d: bool(s.asof(d))


def _puts(tk, a, b, **kw):
    """Put EOD rows from ThetaData for a ..b (dates), over the ticker's symbol segments (FB -> META)."""
    out = []
    for sym, x0, y0 in data._segments(tk, a.date(), b.date()):
        for x in pd.date_range(x0, y0, freq="300D"):                    # the API takes at most 365 days per call
            y = min(x + pd.Timedelta(days=299), pd.Timestamp(y0))
            df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(
                symbol=sym.replace(".", ""), start_date=x.date(), end_date=y.date(), **({"right": "put"} | kw))), f"{tk} {x.date()}")
            if df is not None:
                df["date"] = pd.to_datetime(df["created"]).dt.tz_localize(None).dt.normalize()
                out.append(df[["date", "expiration", "strike", "right", "bid", "ask"]])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["date", "expiration", "strike", "right", "bid", "ask"])


def chain_day(tk, d, right="put"):
    """One session's puts (or calls) up to 800 DTE, 60 strikes around spot (cached)."""
    return data._cached(f"leaps/{tk}/{d:%Y%m%d}" + ("" if right == "put" else "_call"), lambda: _puts(tk, d, d, expiration="*", max_dte=800, strike_range=60, right=right))


def marks(tk, exp, k, a, b, split, right="put", col="ask"):
    """Daily ask per pre-split share of the put (exp, k) a..b; after a split the OCC-adjusted contract is strike/r with
    r times the contracts, so its ask is scaled by r. shortcut: adjusted strikes are rounded to cents."""
    def build():
        out, m, x = [], 1.0, a
        for s in sorted(d for d in split if a < d <= b) + [b + pd.Timedelta(days=1)]:
            q = _puts(tk, x, min(s - pd.Timedelta(days=1), b), expiration=exp.date(), strike=f"{round(k / m, 2):g}", right=right)
            out.append(q.assign(ask=q.ask * m, bid=q.bid * m))
            m, x = m * split.get(s, 1), s
        return pd.concat(out, ignore_index=True)
    q = data._cached(f"leaps/{tk}/c_{exp:%Y%m%d}_{k:g}_{a:%Y%m%d}" + (f"_{b:%Y%m%d}" if b < exp else "") + ("" if right == "put" else "_call"), build)
    q = q[(q.ask > 0) & (q.ask >= q.bid)]
    return q.set_index("date")[col].astype(float)


def trades(tk, dd, delta, tp):
    """Per-name sequential trades: [dict(entry, exit, credit, strike, marks: Series of buyback price per share)]."""
    b = data.bars(tk)
    a, S = b.adj_close, b.close
    sig = (a / a.rolling(252, min_periods=120).max() - 1 <= -dd)
    sess = list(b.index[b.index >= START])
    top = in_top(tk)
    split = {pd.Timestamp(d): t / f for d, f, t in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    out, i = [], 0
    while i < len(sess) - 1:
        d, f = sess[i], sess[i + 1]
        if not (sig.get(d, False) and top(d)):
            i += 1; continue
        ns = types.SimpleNamespace(chain={f: chain_day(tk, f)}, close=S, tk=tk, divs={})   # shortcut: tree IVs without dividends
        row = pick(Ticker._surface(ns, f, "P", rate.asof(f)), delta, 365, (delta - 0.15, delta + 0.15), COSTS)
        if row is None:
            i += 1; continue
        k, exp, credit = row.strike, row.expiration, row.bid
        end = min(exp, sess[-1])
        mk = marks(tk, exp, k, f, end, split)
        life = [g for g in sess if f <= g <= end]
        mk = mk.reindex(life)
        miss = mk.isna().mean()                                       # quote gaps are carried at the last ask
        mk = mk.ffill().fillna(credit)
        m = np.prod([r for s, r in split.items() if f < s <= end])
        if exp <= sess[-1]:                                           # settle at intrinsic on the expiry close
            mk.iloc[-1] = max(k - S.asof(exp) * m, 0)
        hit = mk[(mk.index > f) & (mk <= tp * credit)]
        if tp and not hit.empty:
            mk = mk[:hit.index[0]]
        out.append(dict(tk=tk, entry=f, exit=mk.index[-1], credit=credit, strike=k, spot=row.spot, marks=mk, miss=miss))
        i = sess.index(mk.index[-1]) + 1
    return out


def portfolio(tr, slots, sess, shares=False):
    """Equity curve from per-name trades taken in date order when a slot is free."""
    by_entry = {}
    for t in tr:
        by_entry.setdefault(t["entry"], []).append(t)
    cash, open_, eq = 1e6, [], {}
    for d in sess:
        cash *= 1 + rate.asof(d) / 252
        for t in [t for t in open_ if t["exit"] < d]:
            open_.remove(t)
        equity = eq[max(eq)] if eq else cash                            # before today's entries
        for t in by_entry.get(d, []):
            if sum(o.get("w", 1) for o in open_) + t.get("w", 1) <= slots:   # w: a half tranche takes half a slot
                if shares:
                    t["n"] = equity / slots * t.get("w", 1) / t["px"][d]; cash -= t["n"] * t["px"][d]
                else:
                    t["n"] = int(equity / slots // (t["strike"] * 100))
                    cash += t["n"] * 100 * t["credit"]
                if t["n"]:
                    open_.append(t)
        for t in [t for t in open_ if t["exit"] == d]:            # settle on exit day
            cash += t["n"] * t["px"][d] if shares else -t["n"] * 100 * t["marks"].asof(d)
        eq[d] = cash + sum(t["n"] * t["px"][d] if shares else -t["n"] * 100 * t["marks"].asof(d)
                           for t in open_ if t["exit"] > d)
    return pd.Series(eq)


def stats(e):
    r = e.pct_change().dropna(); yrs = len(r) / 252
    return dict(cagr=(e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, vol=r.std() * 252 ** .5,
                sharpe=r.mean() / r.std() * 252 ** .5, max_dd=(e / e.cummax() - 1).min())


if __name__ == "__main__":
    from engine.experiments.income_etfs import total_return   # adj_close is split-only: benchmarks with dividends
    qqq = total_return("QQQ")[0]
    sess = list(qqq.index[qqq.index >= START])
    res, log = {}, []
    for dd in (0.10, 0.20, 0.30):
        for delta in (0.30, 0.50):
            for tp in (0.0, 0.5):
                tr = [t for tk in NAMES for t in trades(tk, dd, delta, tp)]
                n = len(tr)
                for slots in (5, 10):
                    e = portfolio([dict(t) for t in tr], slots, sess)
                    res[f"dd{dd:.0%} d{delta} tp{tp} slots{slots}"] = stats(e) | dict(trades=n,
                        win=np.mean([t["marks"].iloc[-1] < t["credit"] for t in tr]),
                        avg_credit_pct=np.mean([t["credit"] / t["strike"] for t in tr]), miss=np.mean([t["miss"] for t in tr]))
                log += [(dd, delta, tp, t["tk"], t["entry"].date(), t["exit"].date(), t["strike"], round(t["spot"], 2),
                         t["credit"], round(t["marks"].iloc[-1], 2)) for t in tr]
        # shares on the same first-signal days, held 252 sessions
        sh = []
        for t in tr:
            px = total_return(t["tk"])[0]
            ix = px.index.get_loc(t["entry"])
            sh.append(dict(entry=t["entry"], exit=px.index[min(ix + 252, len(px) - 1)], px=px.reindex(sess).ffill()))   # marked on every QQQ session
        for slots in (5, 10):
            res[f"dd{dd:.0%} SHARES 1y slots{slots}"] = stats(portfolio(sh, slots, sess, shares=True)) | dict(trades=len(sh))
    res["QQQ buy-hold"] = stats(qqq.reindex(sess))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(res).T.round(3).to_string())
    _dst = data.ROOT / "leaps_dip_trades.csv"
    _tmp = str(_dst) + ".tmp"
    pd.DataFrame(log, columns="dd delta tp tk entry exit strike spot credit last".split()).to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)

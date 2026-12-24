"""Two option-flow ideas (2026-12-16), cached data only.
  earn    Earnings follow-through after the option reset: on the reaction session of a report (R, or R+1 after the close)
          with |open / prior close - 1| >= GAP, buy a ~30 DTE debit spread in the gap's direction (long ATM, short 5% OTM,
          same expiry) at that session's 10:30 5m asks (short leg at its bid; ThetaData chain_5m, strikes around the 10:25
          bar's close). 'persist' = the 10:25 bar closed beyond the 09:30 open in the gap's direction (Polygon 5m bars),
          'fade' = back the other way. Exit at the EOD bid (short leg at its ask) after 10 and 20 sessions, or at
          intrinsic on expiry. Return on the debit. Every stock with cached chain_eod years (EODHD earnings fetched).
          'earn eod' = old fallback: closing asks, persist = closed beyond the open.
  oiflow  Opening put flow near the final wheel's put strike (Cboe Open-Close proxy): for every put the final wheel sells,
          the prior session's QQQ put volume at strikes within 2% of the sold strike in the sold expiry, over its median of
          the 20 sessions before (same construct around each day's 0.20-delta strike at the nearest ~7 DTE expiry), and
          the open-interest change on those contracts (OCC count before the sale session minus the one before). Terciles
          vs credit / strike, IV, delta and the put's P&L / strike (premium - buy-back ask or assignment intrinsic).
  deck-stack exec backend -- python -m engine.experiments.wheel_ten2_flow earn|oiflow"""
import dataclasses
import sys
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

GAP, WIDTH = (0.03, 0.05), 0.05
ETFS = {"GLD", "IWM", "QLD", "QQQ", "SPY", "TLT", "TQQQ", "XSP", "XLE", "XLF", "XLI", "XLP", "XLV"}


def yearly(fn, tk, y):
    """fn(tk, y), but the running year from its newest cached copy: data._year_key would delete it and re-fetch."""
    if y < pd.Timestamp.today().year:
        return fn(tk, y)
    f = sorted((data.ROOT / fn.__name__ / tk).glob(f"{y}_*.parquet"))
    return pd.read_parquet(f[-1]) if f else fn(tk, y)


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std() * len(x) ** .5 if len(x) > 1 else np.nan


def earn(eod=False):
    rows = []
    for tk in sorted(p.name for p in (data.ROOT / "chain_eod").iterdir() if p.name not in ETFS):
        try:
            ev = data.earnings(tk)
        except Exception as e:
            print(tk, "no earnings", e); continue
        b = data.bars(tk)
        sess = b.index
        ch = {}
        for d, w in zip(pd.to_datetime(ev.report_date), ev["when"]):
            j = sess.searchsorted(d) + (w == "AfterMarket")
            if j < 1 or j >= len(sess) or sess[j] < pd.Timestamp("2020-03-02"):
                continue
            r = sess[j]; o, c, pc = b.open.iloc[j], b.close.iloc[j], b.close.iloc[j - 1]
            g = o / pc - 1
            if abs(g) < min(GAP):
                continue
            y = r.year
            if y not in ch:
                try:
                    assert any((data.ROOT / "chain_eod" / tk).glob(f"{y}*.parquet"))  # cached years only
                    ch[y] = yearly(data.chain_eod, tk, y).set_index("date").sort_index()
                except Exception:
                    ch[y] = None
            if ch[y] is None or r not in ch[y].index:
                continue
            right, sgn = ("C", 1) if g > 0 else ("P", -1)
            q = ch[y].loc[[r]]
            q = q[(q.right == right) & (q.bid > 0)]
            dte = (q.expiration - r).dt.days
            if q.empty:
                continue
            ex = q.expiration[(dte - 30).abs() == (dte - 30).abs().min()].iloc[0]
            q = q[q.expiration == ex]
            px, o0 = c, o
            if not eod:                                            # 10:30: 5m bars + 5m quotes of that expiry
                try:
                    m = data.bars_5m(tk, r.date())
                    px, o0 = m.close.at_time("10:25").iloc[0], m.open.iloc[0]
                    q = data.chain_5m(tk, r.date(), ex.date())
                    q = q[(q.right == right) & (q.bid > 0) & (q.ask >= q.bid) & (q.timestamp.dt.strftime("%H:%M") == "10:30")]
                except Exception as e:
                    print(tk, r.date(), "no 5m", e); continue
                if q.empty:
                    continue
            lk = q.strike.iloc[(q.strike - px).abs().argmin()]
            sk = q.strike.iloc[(q.strike - px * (1 + sgn * WIDTH)).abs().argmin()]
            if lk == sk:
                continue
            L, Sh = q[q.strike == lk].iloc[0], q[q.strike == sk].iloc[0]
            debit = L.ask - Sh.bid
            if debit <= 0:
                continue
            out = dict(tk=tk, date=r, gap=g, persist=np.sign(px - o0) == np.sign(g), debit_pct=debit / px)
            if ex > sess[-1]:                                      # expiry past the data
                continue
            xs = sess.searchsorted(ex, "right") - 1
            for h in (10, 20, 99):
                k = min(j + h, xs)
                d2 = sess[k]
                if d2 >= ex or h == 99:                            # held to expiry: intrinsic at the close
                    s = b.close.iloc[xs]
                    v = min(max(sgn * (s - lk), 0), abs(sk - lk))
                else:
                    if d2.year not in ch:
                        f = any((data.ROOT / "chain_eod" / tk).glob(f"{d2.year}*.parquet"))
                        ch[d2.year] = yearly(data.chain_eod, tk, d2.year).set_index("date").sort_index() if f else None
                    c2 = ch[d2.year]
                    z = c2.loc[[d2]] if c2 is not None and d2 in c2.index else None
                    z = z[(z.right == right) & (z.expiration == ex)] if z is not None else None
                    lq, sq = (z[z.strike == lk], z[z.strike == sk]) if z is not None else ([], [])
                    v = lq.bid.iloc[0] - sq.ask.iloc[0] if len(lq) and len(sq) else np.nan
                out[f"r{h if h < 99 else 'exp'}"] = v / debit - 1
            out["stock20"] = sgn * (b.adj_close.iloc[min(j + 20, len(sess) - 1)] / b.adj_close.iloc[j] - 1)
            rows.append(out)
    df = pd.DataFrame(rows)
    print(f"{len(df)} reaction sessions with |gap| >= {min(GAP):.0%} and a quotable spread, "
          f"{df.date.min():%Y-%m} .. {df.date.max():%Y-%m}")
    res = []
    for gmin in GAP:
        for p in (True, False):
            s = df[(df.gap.abs() >= gmin) & (df.persist == p)]
            for side, s2 in (("all", s), ("up", s[s.gap > 0]), ("down", s[s.gap < 0])):
                res.append({"gap>=": gmin, "group": "persist" if p else "fade", "side": side, "n": len(s2),
                            "debit %": 100 * s2.debit_pct.mean()} |
                           {f"{c} mean": 100 * s2[c].mean() for c in ("r10", "r20", "rexp")} |
                           {f"{c} t": tstat(s2[c]) for c in ("r10", "r20", "rexp")} |
                           {"win20": (s2.r20 > 0).mean(), "stock20 %": 100 * s2.stock20.mean()})
    print(pd.DataFrame(res).round(2).to_string(index=False))
    for gmin in GAP:                                               # persist minus fade, Welch t
        s = df[df.gap.abs() >= gmin]
        a, f = s[s.persist], s[~s.persist]
        for c in ("r10", "r20", "rexp"):
            d = a[c].mean() - f[c].mean()
            se = (a[c].var() / a[c].count() + f[c].var() / f[c].count()) ** .5
            print(f"gap>={gmin:.0%} {c}: persist - fade {100 * d:+.1f} pts, t {d / se:.2f}")
    print("by year (gap>=5%, persist, r20):", df[(df.gap.abs() >= .05) & df.persist].groupby(df.date.dt.year).r20.agg(["count", "mean"]).round(2).to_dict("index"))


def oiflow():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    sess = pd.DatetimeIndex(bt.sessions)
    e, log = wheel(bt, "QQQ", rules(bt, "QQQ")["down+intra"], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                   puts=~pd.Series(earnings_block(bt.sessions), sess))
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    years = range(sess[0].year, sess[-1].year + 1)
    ch = pd.concat([yearly(data.chain_eod, "QQQ", y) for y in years])
    ch = ch[ch.right == "P"].set_index("date").sort_index()
    try:
        oi = pd.concat([yearly(data.open_interest, "QQQ", y) for y in years])
        oi = oi[oi.right == "P"].set_index(["date", "expiration", "strike"]).open_interest.sort_index()
    except Exception as ex:
        print("no open interest", ex); oi = None

    def near_vol(d, ex, k):
        z = ch.loc[[d]] if d in ch.index else None
        if z is None:
            return np.nan
        z = z[(z.expiration == ex) & ((z.strike / k - 1).abs() <= 0.02)]
        return z.volume.sum()

    def doi(f, ex, k):                                             # OI before f minus OI before the prior session
        if oi is None:
            return np.nan
        i = sess.get_loc(f)
        try:
            a, b = oi.loc[f].loc[ex], oi.loc[sess[i - 1]].loc[ex]
        except KeyError:
            return np.nan
        a, b = a[(a.index / k - 1).__abs__() <= 0.02], b[(b.index / k - 1).__abs__() <= 0.02]
        return a.sum() - b.reindex(a.index).fillna(0).sum()

    base = {}                                                      # daily construct for the 20-session median
    for d in sess:
        r = pick(t.surface(d, "P", bt.rate[d]), 0.20, 7, (0.1, 0.3), bt.cfg.costs)
        base[d] = near_vol(d, r.expiration, r.strike) if r is not None else np.nan
    base = pd.Series(base)
    med = base.shift(1).rolling(20, min_periods=10).median()

    rows, ex_by = [], {}
    sales = [l for l in log if l[1] == "sold P"]
    ends = [l for l in log if l[1] in ("rolled", "assigned")]
    for f, _, k, bid, ex in sales:
        f, ex = pd.Timestamp(f), pd.Timestamp(ex)
        i = sess.get_loc(f)
        if i < 21 or ex > sess[-1]:                                # expiry past the data end: P&L unknown
            continue
        p = sess[i - 1]
        end = next((l for l in ends if pd.Timestamp(l[0]) >= f and pd.Timestamp(l[0]) <= ex), None)
        cost = 0.0
        if end is not None and end[1] == "rolled":
            g = sess[sess.get_loc(pd.Timestamp(end[0])) + 1]
            s = t.surface(g, "P", bt.rate[g])
            q = s[(s.strike == k) & (s.expiration == ex)] if s is not None else []
            cost = q.ask.iloc[0] if len(q) else max(k - S[g], 0)
        elif end is not None:
            cost = max(k - S[pd.Timestamp(end[0])], 0)
        s = t.surface(f, "P", bt.rate[f])
        q = s[(s.strike == k) & (s.expiration == ex)] if s is not None else []
        rows.append(dict(date=f, vol_ratio=near_vol(p, ex, k) / med[p] if med[p] > 0 else np.nan,
                         doi=doi(f, ex, k), vol=near_vol(p, ex, k), credit=bid / k, iv=q.iv.iloc[0] if len(q) else np.nan,
                         delta=abs(q.delta.iloc[0]) if len(q) else np.nan, pnl=(bid - cost) / k,
                         end=end[1] if end else "expired"))
    df = pd.DataFrame(rows)
    df["doi_share"] = df.doi / df.vol.replace(0, np.nan)
    print(f"{len(df)} wheel puts, {df.date.min():%Y-%m} .. {df.date.max():%Y-%m}; OI cached: {oi is not None}")
    X = np.column_stack([np.ones(len(df)), df.iv.fillna(df.iv.mean()), df.delta.fillna(df.delta.mean())])
    resid = df.pnl - X @ np.linalg.lstsq(X, df.pnl, rcond=None)[0]   # P&L net of IV and delta
    df["pnl_res"] = resid
    for col in ("vol_ratio", "doi", "doi_share"):
        x = df.dropna(subset=[col])
        if len(x) < 30:
            print(col, "too few", len(x)); continue
        x = x.assign(tq=pd.qcut(x[col].rank(method="first"), 3, labels=["low", "mid", "high"]))
        g = x.groupby("tq", observed=True).agg(n=("pnl", "size"), signal=(col, "median"), credit_bp=("credit", lambda s: 1e4 * s.mean()),
                                               iv=("iv", "mean"), delta=("delta", "mean"), pnl_bp=("pnl", lambda s: 1e4 * s.mean()),
                                               pnl_res_bp=("pnl_res", lambda s: 1e4 * s.mean()),
                                               assigned=("end", lambda s: (s == "assigned").mean()), rolled=("end", lambda s: (s == "rolled").mean()))
        print(f"\n{col} terciles\n" + g.round(3).to_string())
        hi, lo = x[x.tq == "high"], x[x.tq == "low"]
        for c in ("credit", "pnl", "pnl_res"):
            d = hi[c].mean() - lo[c].mean()
            se = (hi[c].var() / len(hi) + lo[c].var() / len(lo)) ** .5
            print(f"  high - low {c}: {1e4 * d:+.1f} bp, t {d / se:.2f}")
        for nm, sl in (("IS <=2023", x[x.date <= "2023-12-31"]), ("OOS 2024+", x[x.date > "2023-12-31"])):
            h2, l2 = sl[sl.tq == "high"], sl[sl.tq == "low"]
            print(f"  {nm}: high - low pnl_res {1e4 * (h2.pnl_res.mean() - l2.pnl_res.mean()):+.1f} bp (n {len(h2)}/{len(l2)})")


if __name__ == "__main__":
    fn = {"earn": earn, "oiflow": oiflow}[sys.argv[1]]
    fn(True) if sys.argv[2:3] == ["eod"] else fn()

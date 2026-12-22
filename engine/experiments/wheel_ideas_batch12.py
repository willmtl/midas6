"""Six add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Fees $0.65/contract on overlay legs.
  1 tv       covered call sold only when its time value (mid - intrinsic) per calendar day clears a floor (% of spot).
  2 diag     assigned-share hedge: long 30d put at 0.97 S (rolled at 7d left) alone vs + short weekly put at 0.94 S.
  3 skew     semis 30d put skew (IV 0.25d - IV 0.50d; NVDA AVGO AMD MU QCOM TXN AMAT KLAC, SMH chains not cached) minus
             QQQ skew, 5d jump over its trailing 90th pct: put losses after it; lev 0.5 for 1/5 sessions vs constant lev.
  4 rebound  QQQ first close 3%/5% under its 20d high: debit in a 7d 0.40/0.20 put spread vs half that + half a 42d
             0.50/0.25 call spread. Per $ debit, held to expiry; 1%-of-equity overlay on the wheel.
  5 bracket  base puts replayed on 5-min NBBO: resting take at x premium (fills at the limit when ask <= it) and a loss
             trigger at m premium (fills at the ask) vs the same check on the close vs hold to expiry.
  6 evdiag   CPI / FOMC: buy the first put expiring on/after the release at the prior close (0.50 / 0.30 delta), alone vs
             + short 0.20-delta put ~21d out; both closed at the release-day close.
Usage: python -m engine.experiments.wheel_ideas_batch12 [tv diag skew rebound bracket evdiag]
"""
import dataclasses
import inspect
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.65 / 100                                              # per share-equivalent per leg
SEMIS = ("NVDA", "AVGO", "AMD", "MU", "QCOM", "TXN", "AMAT", "KLAC")
SRC = inspect.getsource(WH.wheel)
A = '                if row is not None:\n                    n = ch[1] if ch is not None else sh // 100 if right == "C" else'
assert SRC.count(A) == 1
SRC = SRC.replace(A, '''                if row is not None and right == "C" and TVM is not None:
                    TVLOG.append(((row.bid + row.ask) / 2 - max(S[f] - row.strike, 0)) / max((pd.Timestamp(row.expiration) - f).days, 1) / S[f])
                    row = row if TVM < 0 or len(TVLOG) <= 10 or TVLOG[-1] >= np.percentile(TVLOG[:-1], TVM) else None   # TVM = percentile of earlier candidates (expanding), -1 = log only
''' + A)
exec(SRC, WH.__dict__)
TVLOG = []
mid = lambda r: (r.bid + r.ask) / 2


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def chain(t, bt, d, dte, tol, right="P"):
    s = t.surface(d, right, bt.rate[d])
    if s is None or s.empty:
        return None
    u = s.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    return s[s.dte == e] if abs(e - dte) <= tol else None


def by_delta(s, dl):
    return s.iloc[(s.delta.abs() - dl).abs().argmin()]


def by_strike(s, k):
    return s.iloc[(s.strike - k).abs().argmin()]


def run(bt, name, lev=1.0, tvm=None, quiet=False):
    WH.__dict__.update(TVM=tvm, TVLOG=TVLOG); TVLOG.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK, fill=0.5, lev=lev)
    if not quiet:
        pr(name, e)
    return e, log


def pr(name, e):
    s = WH.stats(e)
    yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
    print(f"{name:40s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} "
          f"{s['cagr 2023+'] * 100:6.2f} {yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f}", flush=True)


def by_year(df, col, date="d"):
    return " ".join(f"{y}:{g[col].mean() * 100:+.1f}({len(g)})" for y, g in df.groupby(df[date].dt.year))


# 1 -------------------------------------------------------------------------------------------------------------------
def tv_test(bt):
    print("-- 1 covered-call time value per day floor")
    run(bt, "base (logging call time value)", tvm=-1, quiet=True)
    q = np.percentile(TVLOG, [10, 25, 50, 75])
    print(f"  call TV/day % of spot: n {len(TVLOG)} p10/25/50/75 " + "/".join(f"{x * 100:.4f}" for x in q))
    for p, m in zip((10, 25, 50, 75), q):
        e, log = run(bt, f"TV/day >= p{p}", tvm=p, quiet=True)
        pr(f"TV/day >= expanding p{p} (full-sample {m * 100:.4f}%) calls {sum(l[1] == 'sold C' for l in log)}", e)


# 2 -------------------------------------------------------------------------------------------------------------------
def holdings(bt, log):
    """(start, end) session pairs while the wheel holds shares."""
    out, a = [], None
    for l in log:
        if l[1] == "assigned":
            a = l[0]
        elif l[1] == "called away" and a is not None:
            out.append((a, l[0])); a = None
    if a is not None:
        out.append((a, bt.sessions[-1]))
    return out


def diag_test(bt, e0, log):
    print("-- 2 share hedge: 30d put at 0.97 S vs diagonal (+ short weekly at 0.94 S); per share, mid + fee")
    t = bt.t["QQQ"]; S = t.close; sess = pd.DatetimeIndex(bt.sessions)
    res = {}
    for kind in ("plain", "diag"):
        pnl = pd.Series(0.0, sess); prem = lost = 0.0
        for a, b in holdings(bt, log):
            days = sess[(sess >= a) & (sess <= b)]
            L = W = None
            for j, d in enumerate(days):
                last = j == len(days) - 1
                for leg, sgn in ((L, 1), (W, -1)):
                    if leg is None:
                        continue
                    if d >= leg["exp"]:
                        v = max(leg["k"] - S[d], 0)
                    else:
                        q = WH.quote(t, bt, d, dict(right="P", strike=leg["k"], expiration=leg["exp"]))
                        v = mid(q) if q is not None else max(leg["k"] - S[d], 0)
                    pnl[d] += sgn * (v - leg["v"]); leg["v"] = v
                if L and (d >= L["exp"] or (L["exp"] - d).days <= 7 or last):
                    if d < L["exp"]:
                        pnl[d] -= FEE
                    L = None
                if W and (d >= W["exp"] or last):
                    if d < W["exp"]:
                        pnl[d] -= FEE
                    elif S[d] < W["k"]:
                        lost += W["k"] - S[d]
                    W = None
                if last:
                    continue
                if L is None and (s := chain(t, bt, d, 30, 8)) is not None:
                    r = by_strike(s, 0.97 * S[d]); L = dict(k=r.strike, exp=r.expiration, v=mid(r)); pnl[d] -= FEE; prem += mid(r)
                if kind == "diag" and W is None and (s := chain(t, bt, d, 7, 3)) is not None:
                    r = by_strike(s, 0.94 * S[d]); W = dict(k=r.strike, exp=r.expiration, v=mid(r)); pnl[d] -= FEE; prem -= mid(r)
        h = pnl / S.shift(1)
        res[kind] = h
        print(f"  {kind}: net premium {prem:.1f} $/sh, short assigned give-back {lost:.1f} $/sh, total hedge P&L {pnl.sum():+.1f} $/sh, "
              f"P&L on QQQ -2% days {h[S.pct_change() < -0.02].sum() * 100:+.1f}% of spot")
    r0 = e0.pct_change().fillna(0)
    for kind, h in res.items():
        for k in (0.5, 1.0):
            pr(f"  {kind} hedge x{k}", e0.iloc[0] * (1 + r0 + k * h.reindex(r0.index).fillna(0)).cumprod())


# 3 -------------------------------------------------------------------------------------------------------------------
def skew_series(bt, tk):
    fp = Path(f".data/skew30_{tk}.parquet")
    if fp.exists():
        return pd.read_parquet(fp)["skew"]
    t = bt.t[tk]; out = {}
    for d in bt.sessions:
        try:
            s = chain(t, bt, d, 30, 10)
        except Exception:
            s = None
        if s is not None and len(s := s[s.iv.notna() & (s.iv > 0)]) > 4:
            out[d] = by_delta(s, 0.25).iv - by_delta(s, 0.50).iv
    x = pd.Series(out, dtype=float); len(x) and x.to_frame("skew").to_parquet(fp)   # no chains: do not cache an empty series
    return x


def skew_test(bt, log):
    print("-- 3 semis skew minus QQQ skew (30d IV 0.25d - 0.50d), 5d jump > trailing 90th pct")
    semi = pd.concat({tk: skew_series(bt, tk) for tk in SEMIS}, axis=1)
    print("  semis coverage (days): " + " ".join(f"{c}:{semi[c].notna().sum()}" for c in semi))
    rel = (semi.mean(axis=1) - skew_series(bt, "QQQ")).dropna()
    jump = rel - rel.shift(5)
    sig = (jump > jump.rolling(252, min_periods=120).quantile(0.9).shift(1)).reindex(bt.sessions).fillna(False)
    S = bt.t["QQQ"].close; sess = pd.DatetimeIndex(bt.sessions)
    rows = []
    for l in log:
        if l[1] == "sold P" and pd.Timestamp(l[4]) <= S.index[-1]:   # expiry past the data end: outcome unknown
            f, k, b, x = l[0], l[2], l[3], pd.Timestamp(l[4])
            i = sess.get_loc(f)
            rows.append(dict(d=f, sig=bool(sig.iloc[i - 1]), sig5=bool(sig.iloc[max(i - 5, 0):i].any()),
                             r=(b - max(k - S.asof(x), 0)) / k))
    df = pd.DataFrame(rows)
    for c in ("sig", "sig5"):
        a, z = df[df[c]].r, df[~df[c]].r
        print(f"  {c}: n {len(a)}/{len(df)} put P&L % strike on {a.mean() * 100:+.3f} off {z.mean() * 100:+.3f}; loss rate "
              f"{(a < 0).mean() * 100:.0f}% vs {(z < 0).mean() * 100:.0f}%; worst {a.min() * 100:.2f} vs {z.min() * 100:.2f}")
    for w in (1, 5):
        on = sig.rolling(w, min_periods=1).max().astype(bool)
        lev = pd.Series(np.where(on, 0.5, 1.0), sig.index)
        run(bt, f"lev 0.5 for {w} sessions after jump ({on.mean() * 100:.0f}% days)", lev=lev)
        run(bt, f"constant lev {lev.mean():.3f}", lev=float(lev.mean()))
    for c in (0.9, 0.8):
        run(bt, f"constant lev {c}", lev=c)


# 4 -------------------------------------------------------------------------------------------------------------------
def spread_px(t, bt, d, dte, tol, right, d1, d2):
    s = chain(t, bt, d, dte, tol, right)
    if s is None:
        return None
    a, b = by_delta(s, d1), by_delta(s, d2)
    if a.strike == b.strike:
        return None
    return dict(k1=a.strike, k2=b.strike, exp=a.expiration, debit=mid(a) - mid(b) + 2 * FEE, right=right)


def payoff(sp, S):
    f = (lambda k: max(k - S, 0)) if sp["right"] == "P" else (lambda k: max(S - k, 0))
    return f(sp["k1"]) - f(sp["k2"])


def rebound_test(bt, e0):
    print("-- 4 selloff: 7d 0.40/0.20 put spread vs half + 42d 0.50/0.25 call spread (return on debit)")
    t = bt.t["QQQ"]; S = t.close; sess = pd.DatetimeIndex(bt.sessions)
    hi = S.rolling(20).max()
    for th in (0.03, 0.05):
        trig = (S <= hi * (1 - th)); rows = []; last = -99
        for i, d in enumerate(sess):
            if not trig.get(d, False) or i - last < 10:
                continue
            p = spread_px(t, bt, d, 7, 3, "P", 0.40, 0.20); c = spread_px(t, bt, d, 42, 10, "C", 0.50, 0.25)
            if p is None or c is None or p["debit"] <= 0 or c["debit"] <= 0 or pd.Timestamp(c["exp"]) > S.index[-1]:   # no settlement past the data end
                continue
            last = i
            rp = payoff(p, S.asof(pd.Timestamp(p["exp"]))) / p["debit"] - 1
            rc = payoff(c, S.asof(pd.Timestamp(c["exp"]))) / c["debit"] - 1
            rows.append(dict(d=d, xp=pd.Timestamp(p["exp"]), xc=pd.Timestamp(c["exp"]), put=rp, mix=0.5 * rp + 0.5 * rc, call=rc))
        df = pd.DataFrame(rows)
        for c in ("put", "mix", "call"):
            print(f"  {th:.0%} {c:4s} n {len(df)} mean {df[c].mean() * 100:+.1f}% t {tstat(df[c]):.2f} hit {(df[c] > 0).mean() * 100:.0f}% | {by_year(df, c)}")
        r0 = e0.pct_change().fillna(0)
        for c in ("put", "mix"):
            adj = pd.Series(0.0, r0.index)
            for _, x in df.iterrows():   # 1% of equity spent at entry, payoff on the later leg's expiry (mix: legs apart)
                if c == "put":
                    adj[x.d] -= 0.01; adj[adj.index.asof(x.xp)] += 0.01 * (1 + x.put)
                else:
                    adj[x.d] -= 0.01
                    adj[adj.index.asof(x.xp)] += 0.005 * (1 + x.put); adj[adj.index.asof(min(x.xc, sess[-1]))] += 0.005 * (1 + x.call)
            pr(f"  overlay {th:.0%} {c} 1%/trigger", e0.iloc[0] * (1 + r0 + adj).cumprod())


# 5 -------------------------------------------------------------------------------------------------------------------
C5 = Path("engine/.cache/chain5m/QQQ")


def bars5(d, x, k):
    fp = C5 / f"{d:%Y%m%d}_{x:%Y%m%d}.parquet"
    if not fp.exists():
        return None
    q = pd.read_parquet(fp)
    q = q[(q.right == "P") & np.isclose(q.strike, k) & (q.ask > 0) & (q.ask >= q.bid)]
    return q.sort_values("timestamp").drop_duplicates("timestamp")[["timestamp", "bid", "ask"]] if len(q) else None


def bracket_test(bt, log):
    print("-- 5 intraday bracket vs close check vs hold (per put, P&L in bp of strike; premium = logged bid)")
    S = bt.t["QQQ"].close; sess = pd.DatetimeIndex(bt.sessions)
    puts = [(l[0], l[2], l[3], pd.Timestamp(l[4])) for l in log if l[1] == "sold P"]
    rules = [(0.5, None), (0.25, None), (None, 2), (None, 3), (0.5, 2), (0.5, 3), (0.25, 3)]
    rows, miss = [], 0
    for f, k, p0, x in puts:
        days = sess[(sess > f) & (sess <= x)]
        bs = [bars5(d, x, k) for d in days]
        if not len(days) or any(b is None for b in bs):
            miss += 1; continue
        hold = p0 - max(k - S.asof(x), 0)
        r = dict(d=f, hold=hold / k)
        for tp, m in rules:
            name = f"tp{tp}_sl{m}"
            intra = daily = None; first = None
            for j, (d, b) in enumerate(zip(days, bs)):
                if intra is None:
                    for ts, bid, ask in b.itertuples(index=False):
                        if tp and ask <= tp * p0:
                            intra = p0 - tp * p0; first = "tp"; break
                        if m and ask >= m * p0:
                            intra = p0 - ask; first = "sl"; break
                if daily is None and d < x:
                    c = b.iloc[-1]
                    if tp and c.ask <= tp * p0:
                        daily = p0 - c.ask
                    elif m and c.ask >= m * p0:
                        daily = p0 - c.ask
            r[name + "_i"] = (intra if intra is not None else hold) / k
            r[name + "_d"] = (daily if daily is not None else hold) / k
            r[name + "_f"] = first
        rows.append(r)
    df = pd.DataFrame(rows)
    print(f"  puts replayed {len(df)}, skipped (missing 5-min file) {miss}; hold mean {df.hold.mean() * 1e4:+.1f} bp")
    for tp, m in rules:
        n = f"tp{tp}_sl{m}"
        di, dd = df[n + "_i"] - df.hold, df[n + "_d"] - df.hold
        sl = df[df[n + "_f"] == "sl"]
        rec = ((sl.hold > 0).mean() * 100) if len(sl) else np.nan
        print(f"  {n:12s} intraday {df[n + '_i'].mean() * 1e4:+6.1f} bp (vs hold {di.mean() * 1e4:+5.1f} t {tstat(di):5.2f}) | "
              f"close check {df[n + '_d'].mean() * 1e4:+6.1f} (vs hold {dd.mean() * 1e4:+5.1f} t {tstat(dd):5.2f}) | "
              f"fired tp {(df[n + '_f'] == 'tp').sum()} sl {len(sl)}, sl puts that ended in profit if held {rec:.0f}%")
        print(f"      by year intraday-hold: {by_year(df.assign(x=di * 100), 'x')}")


# 6 -------------------------------------------------------------------------------------------------------------------
def evdiag_test(bt):
    print("-- 6 event put alone vs reverse diagonal (short 0.20d ~21d put), entry prior close, exit release-day close")
    t = bt.t["QQQ"]; S = t.close; sess = pd.DatetimeIndex(bt.sessions)
    ev = pd.read_parquet(data.ROOT / "events_us.parquet")   # CPI + Fed decisions, built by wheel_ideas.events()
    ev = ev.assign(date=pd.to_datetime(ev.date))
    rows = []
    for _, e in ev.iterrows():
        i = sess.searchsorted(e.date)
        if i < 1 or i >= len(sess) or sess[i] != e.date:
            continue
        d0, d1 = sess[i - 1], sess[i]
        s = t.surface(d0, "P", bt.rate[d0])
        if s is None or s.empty:
            continue
        near_ = s[pd.to_datetime(s.expiration) >= d1]
        if near_.empty:
            continue
        near_ = near_[near_.expiration == near_.expiration.min()]
        far = chain(t, bt, d0, 21, 7)
        if far is None:
            continue
        sh = by_delta(far, 0.20)
        q1 = lambda r: WH.quote(t, bt, d1, dict(right="P", strike=r.strike, expiration=r.expiration))
        for dl in (0.50, 0.30):
            lg = by_delta(near_, dl)
            if sh.strike >= lg.strike:
                continue
            a, b = q1(lg), q1(sh)
            xl = max(lg.strike - S[d1], 0) if pd.Timestamp(lg.expiration) <= d1 else (mid(a) if a is not None else np.nan)
            xs = mid(b) if b is not None else np.nan
            al = xl - mid(lg) - 2 * FEE
            rows.append(dict(d=d1, type="CPI" if e.type == "CPI" else "FOMC", dl=dl, alone=al / S[d0],
                             diag=(al + mid(sh) - xs - 2 * FEE) / S[d0], saved=mid(sh) / mid(lg), qqq=S[d1] / S[d0] - 1,
                             alone_nat=(xl - lg.ask - 2 * FEE - (lg.ask - lg.bid) / 2) / S[d0],
                             diag_nat=(xl - lg.ask - (lg.ask - lg.bid) / 2 + sh.bid - (b.ask if b is not None else np.nan) - 4 * FEE) / S[d0]))
    df = pd.DataFrame(rows).dropna()
    for (ty, dl), g in df.groupby(["type", "dl"]):
        dn = g.qqq < -0.01
        print(f"  {ty} {dl:.2f}d n {len(g)} premium saved {g.saved.mean() * 100:.0f}% | alone {g.alone.mean() * 100:+.3f}% t {tstat(g.alone):.2f} "
              f"diag {g.diag.mean() * 100:+.3f}% t {tstat(g.diag):.2f} | natural alone {g.alone_nat.mean() * 100:+.3f} diag {g.diag_nat.mean() * 100:+.3f} | "
              f"QQQ<-1% days ({dn.sum()}): alone {g.alone[dn].mean() * 100:+.2f} diag {g.diag[dn].mean() * 100:+.2f} | worst diag {g.diag.min() * 100:.2f}")
        print(f"      by year diag: {by_year(g, 'diag')}")


BLK = None


def main():
    global BLK
    what = sys.argv[1:] or ["tv", "diag", "skew", "rebound", "bracket", "evdiag"]
    uni = ("SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL") + (SEMIS[1:] if "skew" in what else ())
    bt = Backtest(dataclasses.replace(Config(), universe=uni), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    print(f"{'run':40s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    e0, log = run(bt, "base")
    if "tv" in what:
        tv_test(bt)
    if "diag" in what:
        diag_test(bt, e0, log)
    if "skew" in what:
        skew_test(bt, log)
    if "rebound" in what:
        rebound_test(bt, e0)
    if "bracket" in what:
        bracket_test(bt, log)
    if "evdiag" in what:
        evdiag_test(bt)


if __name__ == "__main__":
    main()

"""Ten user ideas on the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12:
  1 combo   +roll as one complex order vs two legs: 5-min chains at the fill session (15:40 legs, drift of the new put's mid
            over the next 5/10 minutes = leg risk) and the EOD half-spreads at stake per year.
  2 hurdle  +roll only if the new 0.20-delta put earns a net mid credit >= x of strike, or its strike is >= x lower.
  3 pin     AH: expiry assignment decided by the next open (proxy for the after-hours price the holder exercises on);
            pin: a short within PIN of its strike on the expiry close is bought back there (mid) instead.
  4 half    calls on half the shares (at least 1 contract) instead of all.
  5 cspread after a call-away also buy a ~7d 0.50-delta / +k% QQQ call spread with budget x equity (mid), held to expiry.
  6 stress  puts sized so the loss at QQQ -5% / IV +10 pts <= B x equity (cap 2x cash), vs fixed lev at the same mean exposure.
  7 parity  bull call vs bull put spread, same strikes (K2 = 0.20-delta put, K1 = K2 - 2%), 7d: executable cost after parity.
  9 fund    weekly book: 0.20/-3% put spread, part of its credit on a 0.30-delta / +2% call spread, vs put spread alone at the
            same max loss per week.
  10 straddle ATM ~7d QQQ straddle bought the session after the last mega-cap report of each earnings season.
Idea 8 (customer buy-to-open flow) is not testable: Cboe Open-Close is paid, 5-min chains have no volume.
"""
import dataclasses
import inspect
import sys

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FLAGS = dict(PIN=None, AH=False, ROLLMIN=None, CALLFRAC=1, CSPREAD=None, STRESS=None)
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; cs = []"),
    ('''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None\n''',
     '''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None
        for c in [c for c in cs if d >= c["exp_s"]]:
            cs.remove(c); cash += (max(S[d] - c["k1"], 0) - max(S[d] - c["k2"], 0)) * 100 * c["n"]
        if PIN and short and d >= short["exp_s"] and abs(S[d] / short["strike"] - 1) < PIN:
            q = t.quote(d, short["right"], short["strike"], short["expiration"])
            if q is not None:
                cash -= (q[1] - fill * (q[1] - q[0])) * 100 * short["n"]; short = None; xp = exp_same; log.append((d, "pinned"))
'''),
    ('''            if short["right"] == "P" and S[d] < k:''',
     '''            SX = t.bars.open.get(sess[i + 1], S[d]) if AH and i + 1 < len(sess) else S[d]
            if short["right"] == "P" and SX < k:'''),
    ('''elif short["right"] == "C" and S[d] > k:''', '''elif short["right"] == "C" and SX > k:'''),
    ('''log.append((d, "called away")); xp = False''',
     '''log.append((d, "called away")); xp = False; cash -= buy_cs(t, bt, d, cash + sh * S[d], cs, sess, i) if CSPREAD else 0'''),
    ('''                if qf is not None:\n                    cash -= (qf.ask - fill''',
     '''                if qf is not None and hurdle(t, bt, sess[i + (not same)], short, qf):\n                    cash -= (qf.ask - fill'''),
    ('''sh // 100 if right == "C" else int((lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev) * cash // (row.strike * 100))''',
     '''max(1, int(sh // 100 * CALLFRAC)) if right == "C" else size(int((lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev) * cash // (row.strike * 100)), row, cash, f, bt)'''),
    ('''* 100 * long["n"] if long else 0)\n''',
     '''* 100 * long["n"] if long else 0) + sum((max(S[d] - c["k1"], 0) - max(S[d] - c["k2"], 0)) * 100 * c["n"] for c in cs)\n'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
EXPO = []
mid = lambda r: (r.bid + r.ask) / 2


def hurdle(t, bt, f, short, qf):
    if WH.ROLLMIN is None:
        return True
    row = WH.pick(t.surface(f, "P", bt.rate[f]), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
    if row is None:
        return False
    kind, x = WH.ROLLMIN
    return mid(row) - mid(qf) >= x * short["strike"] if kind == "credit" else row.strike <= short["strike"] * (1 - x)


def size(n, row, cash, f, bt):
    if WH.STRESS is not None:
        B, maxlev = WH.STRESS
        iv = row.iv if np.isfinite(row.iv) else 0.3
        loss = vol.bs_price(row.spot * 0.95, row.strike, row["T"], iv + 0.10, "P", bt.rate[f]) - mid(row)
        n = min(int(maxlev * cash // (row.strike * 100)), int(B * cash // (100 * loss)))
    EXPO.append(n * row.strike * 100 / cash)
    return n


def buy_cs(t, bt, d, eq, cs, sess, i):
    budget, dte, up = WH.CSPREAD
    s = t.surface(d, "C", bt.rate[d])
    row = WH.pick(s, 0.50, dte, (0.35, 0.65), bt.cfg.costs)
    if row is None:
        return 0
    g = s[s.expiration == row.expiration]
    w = g.iloc[(g.strike - row.strike * (1 + up)).abs().argmin()]
    debit = mid(row) - mid(w)
    n = int(budget * eq // (debit * 100)) if debit > 0 else 0
    if n:
        k = np.searchsorted(sess, row.expiration, side="right") - 1
        cs.append(dict(k1=row.strike, k2=w.strike, n=n, exp_s=sess[min(max(k, i + 1), len(sess) - 1)]))
    return n * debit * 100


WH.__dict__.update(hurdle=hurdle, size=size, buy_cs=buy_cs, **FLAGS)


def run(bt, name, lev=1.0, **kw):
    WH.__dict__.update(FLAGS | kw)
    EXPO.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK, fill=0.5, lev=lev)
    s = WH.stats(e)
    n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away", "pinned")}
    yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024) if len(e[:str(y - 1)])}
    print(f"{name:34s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} {s['cagr 2023+'] * 100:6.2f} "
          f"{yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f} expo {np.mean(EXPO):.2f} {n}", flush=True)
    return log


def wheel_runs(bt):
    print(f"{'run':34s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    log = run(bt, "base")
    print("-- 2 roll hurdle")
    for x in (0.0, 0.0005, 0.001, 0.002):
        run(bt, f"net credit >= {x * 100:.2f}% K", ROLLMIN=("credit", x))
    for x in (0.0025, 0.005, 0.01):
        run(bt, f"strike drop >= {x * 100:.2f}%", ROLLMIN=("strike", x))
    print("-- 3 pin")
    run(bt, "AH (assign on next open)", AH=True)
    for p in (0.0025, 0.005):
        run(bt, f"pin {p * 100:.2f}% close-out", PIN=p)
        run(bt, f"AH + pin {p * 100:.2f}% close-out", AH=True, PIN=p)
    print("-- 4 half calls")
    run(bt, "calls on half the shares", CALLFRAC=0.5)
    print("-- 5 call spread after call-away")
    for b in (0.0025, 0.005, 0.01):
        for dte, up in ((7, 0.02), (7, 0.04), (14, 0.04)):
            run(bt, f"cs {b * 100:.2f}% {dte}d +{up * 100:.0f}%", CSPREAD=(b, dte, up))
    print("-- 6 stress sizing (fixed = same mean exposure)")
    run(bt, "fixed lev 1.0")
    base = np.mean(EXPO)
    for B in (0.02, 0.03, 0.04, 0.05):
        run(bt, f"stress B {B * 100:.0f}%", STRESS=(B, 2.0))
        m = np.mean(EXPO)
        run(bt, f"  fixed lev {m / base:.2f}", lev=m / base)
    return log


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def combo_test(bt, log):
    """Idea 1: per +roll, the two legs at the fill session; 5-min chains for leg risk."""
    t = bt.t["QQQ"]
    out, last = [], None
    for j, l in enumerate(log):
        if l[1] == "sold P":
            last = l
        if l[1] != "rolled" or last is None or j + 1 >= len(log) or log[j + 1][1] != "sold P":
            continue
        new = log[j + 1]; f = new[0]
        q0, q1 = t.quote(f, "P", last[2], last[4]), t.quote(f, "P", new[2], new[4])
        if q0 is None or q1 is None:
            continue
        r = dict(f=f, K=new[2], hs=(q0[1] - q0[0] + q1[1] - q1[0]) / 2, prem=(q1[0] + q1[1]) / 2)
        snaps = {}
        for exp, k, key in ((last[4], last[2], "old"), (new[4], new[2], "new")):
            fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{pd.Timestamp(exp):%Y%m%d}.parquet"
            if fn.exists():
                c = pd.read_parquet(fn)
                c = c[(c.right == "P") & (c.strike == k)].assign(hm=lambda x: x.timestamp.dt.strftime("%H:%M")).set_index("hm")
                snaps[key] = c
        if len(snaps) == 2 and {"15:40", "15:45", "15:50"} <= set(snaps["new"].index) and "15:40" in snaps["old"].index:
            o, n0 = snaps["old"].loc["15:40"], snaps["new"].loc["15:40"]
            r |= dict(hs5=(o.ask - o.bid + n0.ask - n0.bid) / 2, d5=mid(snaps["new"].loc["15:45"]) - mid(n0),
                      d10=mid(snaps["new"].loc["15:50"]) - mid(n0), prem5=mid(n0))
        out.append(r)
    df = pd.DataFrame(out)
    print(f"\n== 1 combo roll: {len(df)} rolls ({len(df) / 6.8:.1f}/yr); EOD half-spreads of both legs ${df.hs.mean():.3f}/share "
          f"= {(df.hs / df.prem).mean() * 100:.1f}% of the new premium = {(df.hs / df.K).mean() * 1e4:.2f} bp of strike per roll "
          f"-> {(df.hs / df.K).sum() / 6.8 * 100:.2f}%/yr of notional if a combo filled at the natural instead of mid "
          f"(the backtest already assumes mid on both legs)")
    g = df.dropna(subset=["d5"]) if "d5" in df else df.iloc[:0]
    if len(g):
        print(f"  5-min chains for {len(g)} rolls: 15:40 half-spreads ${g.hs5.mean():.3f} ({(g.hs5 / g.prem5).mean() * 100:.1f}% of premium); "
              f"new put mid drift 15:40->15:45 mean ${g.d5.mean():+.4f} sd {g.d5.std():.4f} (t {tstat(g.d5):.2f}), ->15:50 mean ${g.d10.mean():+.4f} "
              f"sd {g.d10.std():.4f}; |drift 5m| {(g.d5.abs() / g.prem5).mean() * 100:.1f}% of premium")


def legs(t, bt, d, dte=7):
    """Day's puts and calls (surface) at the expiry nearest dte, or None."""
    p, c = t.surface(d, "P", bt.rate[d]), t.surface(d, "C", bt.rate[d])
    if p is None or c is None or p.empty:
        return None
    e = p.dte.unique()[np.argmin(np.abs(p.dte.unique() - dte))]
    if abs(e - dte) > 3:
        return None
    return p[p.dte == e].set_index("strike"), c[c.dte == e].set_index("strike")


def near(g, k):
    return g.iloc[np.abs(g.index - k).argmin()]


def parity_test(bt):
    t, out = bt.t["QQQ"], []
    for d in bt.sessions[::5]:
        L = legs(t, bt, d)
        if L is None:
            continue
        p, c = L
        P2 = p.iloc[(p.delta.abs() - 0.20).abs().argmin()]
        K2 = P2.name; K1 = near(p, K2 * 0.98).name
        if K1 >= K2 or K1 not in c.index or K2 not in c.index:
            continue
        P1, C1, C2 = p.loc[K1], c.loc[K1], c.loc[K2]
        W, DF = K2 - K1, np.exp(-bt.rate[d] * P2["T"])
        out.append(dict(d=d, W=W, put_nat=P2.bid - P1.ask, put_mid=mid(P2) - mid(P1), call_nat=C1.ask - C2.bid, call_mid=mid(C1) - mid(C2), DF=DF,
                        put_cost=(P2.ask - P2.bid + P1.ask - P1.bid) / 2, call_cost=(C1.ask - C1.bid + C2.ask - C2.bid) / 2))
    df = pd.DataFrame(out)
    # same payoff: call spread = W at expiry - put spread; edge of the call route (>0: calls cheaper)
    df["adv_mid"] = df.W * df.DF - df.call_mid - df.put_mid
    df["adv_nat"] = df.W * df.DF - df.call_nat - df.put_nat
    print(f"\n== 7 parity: {len(df)} weekly samples, 7d, K2 = 0.20-delta put strike, K1 = K2 - 2%; mean width ${df.W.mean():.2f}, put credit mid ${df.put_mid.mean():.3f}")
    print(f"  half-spread cost: put legs ${df.put_cost.mean():.3f}, call legs (ITM) ${df.call_cost.mean():.3f}  ({(df.call_cost > df.put_cost).mean() * 100:.0f}% of samples calls dearer)")
    print(f"  call route vs put route, PV $/spread: at mid {df.adv_mid.mean():+.4f} (t {tstat(df.adv_mid):.2f}), at natural {df.adv_nat.mean():+.4f} "
          f"(t {tstat(df.adv_nat):.2f}) = {(df.adv_nat / df.put_mid).mean() * 100:+.1f}% of the put credit")
    print(f"  ex-dividend inside the window (short ITM call K2 early-exercise risk): "
          f"{sum(any(d < x <= d + pd.Timedelta(days=7) for x in t.divs) for d in df.d)} of {len(df)}")


def fund_test(bt, phis=(0.25, 0.5, 1.0)):
    t, sess = bt.t["QQQ"], bt.sessions
    out, i = [], 0
    while i < len(sess) - 1:
        d = sess[i]; L = legs(t, bt, d)
        if L is None:
            i += 1; continue
        p, c = L
        P2 = p.iloc[(p.delta.abs() - 0.20).abs().argmin()]; P1 = near(p, P2.name * 0.97)
        C1 = c.iloc[(c.delta - 0.30).abs().argmin()]; C2 = near(c, C1.name * 1.02)
        k = np.searchsorted(sess, P2.expiration, side="right") - 1
        if P1.name >= P2.name or C2.name <= C1.name or k <= i or pd.Timestamp(P2.expiration) > pd.Timestamp(sess[-1]):   # expiry past the data end
            i += 1; continue
        S = t.close[sess[k]]
        pay_p = -(max(P2.name - S, 0) - max(P1.name - S, 0)); pay_c = max(S - C1.name, 0) - max(S - C2.name, 0)
        for how, sell, buy in (("mid", mid, mid), ("nat", lambda r: r.bid, lambda r: r.ask)):
            cr, db = sell(P2) - buy(P1), buy(C1) - sell(C2)
            W = P2.name - P1.name
            if cr <= 0 or db <= 0:
                continue
            out.append(dict(d=d, how=how, phi=0, r=(cr + pay_p) / (W - cr)))
            out.append(dict(d=d, how=how, phi=-1, r=pay_c / db - 1))           # call spread alone, per $ of debit
            for phi in phis:
                m = phi * cr / db                                   # call spreads per put spread
                out.append(dict(d=d, how=how, phi=phi, r=(cr - m * db + pay_p + m * pay_c) / (W - cr + phi * cr)))
        i = k
    df = pd.DataFrame(out)
    print(f"\n== 9 put spread funds call spread: weekly 0.20-delta / -3% put spread, 0.30-delta / +2% call spread, "
          f"return per $ of max loss, {df[(df.how == 'mid') & (df.phi == 0)].shape[0]} weeks")
    for (how, phi), g in df.groupby(["how", "phi"]):
        r = g.set_index("d").r
        for f in (0.1, 0.2):
            e = (1 + f * r).cumprod(); yrs = (r.index[-1] - r.index[0]).days / 365.25
            s = f"risk {f:.0%}: CAGR {(e.iloc[-1] ** (1 / yrs) - 1) * 100:6.2f} DD {((e / e.cummax().clip(lower=1)) - 1).min() * 100:6.1f}"
            print(f"  {how} {'call spread alone' if phi < 0 else 'put spread alone' if phi == 0 else f'+ call spread {phi:.0%} of credit':28s} mean {r.mean() * 100:+.2f}% t {tstat(r):5.2f} "
                  f"Sharpe {r.mean() / r.std() * 52 ** .5:5.2f} 2020-22 {r[:'2022'].mean() * 100:+.2f}% 2023+ {r['2023':].mean() * 100:+.2f}% 2022 {r['2022'].mean() * 100:+.2f}%  {s}")


def straddle_test(bt):
    t, sess = bt.t["QQQ"], pd.DatetimeIndex(bt.sessions)
    ev = pd.concat([data.earnings(k).report_date for k in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")])
    ev = np.sort(pd.to_datetime(ev[pd.to_datetime(ev) >= "2020-03-01"]).unique())
    last = [a for a, b in zip(ev, list(ev[1:]) + [ev[-1] + np.timedelta64(365, "D")]) if (b - a) > np.timedelta64(30, "D")]
    entry = {sess[sess.searchsorted(pd.Timestamp(a), "right")] for a in last if sess.searchsorted(pd.Timestamp(a), "right") < len(sess)}
    out = []
    for d in sess:
        L = legs(t, bt, d)
        if L is None:
            continue
        p, c = L
        S0 = t.close[d]; K = near(p, S0).name
        if K not in c.index:
            continue
        k = np.searchsorted(sess, p.loc[K].expiration, side="right") - 1
        if k <= sess.get_loc(d) or pd.Timestamp(p.loc[K].expiration) > sess[-1]:   # expiry past the data end
            continue
        pay = abs(t.close[sess[k]] - K)
        cm, ca = mid(p.loc[K]) + mid(c.loc[K]), p.loc[K].ask + c.loc[K].ask
        out.append(dict(d=d, post=d in entry, imp=cm / S0, real=pay / S0, r_mid=pay / cm - 1, r_ask=pay / ca - 1))
    df = pd.DataFrame(out).set_index("d")
    po = df[df.post].copy()
    po["prior_real"] = po.real.expanding().mean().shift()              # realized move after earlier seasons
    po["low"] = po.imp < po.prior_real
    print(f"\n== 10 post-earnings-season straddle: {len(po)} seasons since 2020-03 (entry = session after the last mega-cap report)")
    for name, g in (("all other sessions", df[~df.post]), ("post-season", po), ("post-season, implied < prior realized", po[po.low]),
                    ("post-season, implied >= prior realized", po[~po.low & po.prior_real.notna()])):
        tt = tstat(g.r_mid.iloc[::5] if name == "all other sessions" else g.r_mid)   # daily 7d straddles overlap ~5x: t on every 5th
        print(f"  {name:40s} n {len(g):4d} implied {g.imp.mean() * 100:.2f}% realized {g.real.mean() * 100:.2f}% "
              f"ret mid {g.r_mid.mean() * 100:+.1f}% (t {tt:.2f}) ask {g.r_ask.mean() * 100:+.1f}% hit {(g.r_mid > 0).mean() * 100:.0f}%")


BLK = None


def main():
    global BLK
    what = sys.argv[1:] or ["wheel", "combo", "parity", "fund", "straddle"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    log = wheel_runs(bt) if "wheel" in what else run(bt, "base") if "combo" in what else None
    if "combo" in what:
        combo_test(bt, log)
    if "parity" in what:
        parity_test(bt)
    if "fund" in what:
        fund_test(bt)
    if "straddle" in what:
        straddle_test(bt)


if __name__ == "__main__":
    main()

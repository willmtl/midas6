"""Ten add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Fees $0.65/contract on the add-on legs only
(the base has none). Overlays add their $ P&L to the base equity's daily returns (sized off the base equity).
  1 weekend  open put that would stay open through the weekend: buy back Friday close, sell the same contract Monday
             (close, or 09:45 from the 5-min chain); all weekends or selective (threatened put, down Friday, high RV).
  2 gamma    among 0.15-0.25 delta puts at the picked expiry choose max credit per gamma / per extra loss on a 3% / 5%
             (all pick the 0.25 end: monotone in delta) or the most credit above a log fit of credit on gamma across strikes;
             QQQ drop (IV held), vs nearest 0.20 delta (and max credit as a control).
  3 defend   put threatened (QQQ within x of the strike, >= 2 sessions left): next session buy the same strike one week
             out (calendar), or close outright, or buy a 3% lower put in the same expiry; P&L to the short's expiry vs
             doing nothing, assignment settled at intrinsic.
  4 backsp   after QQQ -5% in 5 sessions (or -8% in 10): ~30d call backspread (sell 1 x 0.50 delta, buy 2 x 0.25) vs bull
             call spread (buy 0.50, sell 0.25), per $ of max loss, held to expiry; overlay at 2% of equity max loss.
  5 trail    share phase: 30d 5% OTM put on the assigned shares, re-struck 5% below QQQ each time it closes step% above the
             last strike's reference (new highs); vs a fixed-strike put rolled at expiry, sized to the same net premium.
  6 egap     after a mega-cap report, QQQ gap >= 0.5% then a 5-min close beyond the first-hour range in the gap's
             direction: ATM / 1.5% OTM debit spread (4-10d), out at 15:55 or the next close; vs ordinary gap days.
  7 blk      open put when the earnings blackout starts: buy it back next session (all / only when losing), restart
             after the window, vs letting it run.
  8 day      7d 0.20/0.10 put spread sold 10:00 and closed 15:55 vs sold 15:55 and closed 10:00 next day, per $ max loss.
  9 floor    skip a new put while (ask - bid + 2 fees) / mid > x; retried next session.
 10 bps      0.5x notional 30d bear put spread (3% / 10% OTM) next to the wheel: hold to expiry vs reset to fresh
             3% / 10% strikes once it is worth >= x of its width with >= 3 sessions left.
  deck-stack exec backend -- python -m engine.experiments.wheel_ideas_batch8 [weekend gamma defend backsp trail egap blk day floor bps]"""
import dataclasses
import inspect
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.65
CACHE = Path(data.ROOT)
SRC = inspect.getsource(WH.wheel)
REP = [
    ('''log.append((f, "sold " + right, row.strike, row.bid, row.expiration))''',
     '''log.append((f, "sold " + right, row.strike, row.bid, row.expiration, n))'''),
    ('''        if exit is not None and sh''',
     '''        if BLKX is not None and short and short["right"] == "P" and BLKX.get(d, False) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            qf, q0 = fquote(t, bt, sess[i + 1], short), fquote(t, bt, d, short)   # losing = at d's close (qf is tomorrow's fill)
            if qf is not None and (not BLKX_LOSS or (q0 is not None and q0.ask > short["bid"])):
                cash -= (qf.ask - fill * (qf.ask - qf.bid) + FEE / 100) * 100 * short["n"]; short = None; log.append((d, "blk"))
        if exit is not None and sh'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
WH.__dict__.update(BLKX=None, BLKX_LOSS=False, FEE=FEE)
mid = lambda q: (q[0] + q[1]) / 2
buy = lambda q, f=0.5: q[1] - f * (q[1] - q[0])
sell = lambda q, f=0.5: q[0] + f * (q[1] - q[0])
BT = T = S = SESS = BLK = CALLS = BASEPICK = None


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def run(**kw):
    return WH.wheel(BT, "QQQ", CALLS, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~BLK, fill=0.5, **kw)


def overlay(e, pnl):
    """Base equity with a $ P&L series added to its daily returns (P&L already sized off the base equity)."""
    r = e.pct_change().fillna(0) + pnl.groupby(level=0).sum().reindex(e.index).fillna(0) / e.shift().bfill()
    return (1 + r).cumprod() * e.iloc[0]


def row(name, e, extra=""):
    s = WH.stats(e)
    yr = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
    print(f"  {name:44s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} "
          f"{s['cagr 2023+'] * 100:6.2f} {yr[2022] * 100:6.1f} {yr[2024] * 100:6.1f} {extra}", flush=True)
    return s


def head(title):
    print(f"\n== {title}\n  {'run':44s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")


def exp_s(exp):
    """Session the option settles on (last session on or before its expiration)."""
    return SESS[max(np.searchsorted(SESS, pd.Timestamp(exp), side="right") - 1, 0)]


def nxt(d, k=1):
    i = SESS.get_loc(d) + k
    return SESS[i] if 0 <= i < len(SESS) else None


def puts(log):
    """Base short puts: fill day, strike, premium, expiry, contracts, settle session, close day, how it ended."""
    out = []
    for j, l in enumerate(log):
        if l[1] != "sold P":
            continue
        p = dict(f=l[0], K=l[2], bid=l[3], exp=l[4], n=l[5], es=max(exp_s(l[4]), nxt(l[0]) or l[0]))
        p["end"], p["how"] = p["es"], "expiry"
        for m in log[j + 1:]:
            if m[1].startswith("sold"):
                break
            if m[1] in ("rolled", "blk") and m[0] < p["es"]:
                p["end"], p["how"] = nxt(m[0]), m[1]; break
            if m[1] == "assigned":
                p["how"] = "assigned"; break
        if p["how"] == "expiry" and pd.Timestamp(p["exp"]) > SESS[-1]:
            continue   # still open at the data end: not settled
        out.append(p)
    return out


def surf_at(d, right, dte, lo=None, hi=None):
    """EOD surface at the expiry nearest dte (within lo..hi calendar days)."""
    s = T.surface(d, right, BT.rate[d])
    if s is None or s.empty:
        return None
    u = np.sort(s.dte.unique()); e = u[np.argmin(np.abs(u - dte))]
    if (lo is not None and e < lo) or (hi is not None and e > hi):
        return None
    return s[s.dte == e]


def nearest(g, col, x):
    return g.loc[(g[col] - x).abs().idxmin()]


def c5(d, exp):
    f = CACHE / "chain5m" / "QQQ" / f"{pd.Timestamp(d):%Y%m%d}_{pd.Timestamp(exp):%Y%m%d}.parquet"
    if not f.exists():
        return None
    q = pd.read_parquet(f)
    q["hm"] = q.timestamp.dt.strftime("%H:%M")
    return q[(q.bid > 0) & (q.ask >= q.bid)]


def c5_files(d):
    return sorted((CACHE / "chain5m" / "QQQ").glob(f"{pd.Timestamp(d):%Y%m%d}_*.parquet"))


def bars5(d):
    f = CACHE / "bars5m" / "QQQ" / f"{pd.Timestamp(d):%Y-%m-%d}.parquet"
    if not f.exists():
        return None
    b = pd.read_parquet(f)
    b.index = b.index.strftime("%H:%M")
    return b


def q5(q, hm, right, k):
    m = q[(q.hm == hm) & (q.right == right) & (q.strike == k)]
    return None if m.empty else (float(m.bid.iloc[0]), float(m.ask.iloc[0]))


def summary(lab, x, extra=""):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < 2:
        print(f"  {lab:44s} n {len(x)}"); return
    print(f"  {lab:44s} n {len(x):4d} mean {x.mean() * 100:7.2f}% t {tstat(x):5.2f} win {(x > 0).mean() * 100:3.0f}% {extra}")


# ------------------------------------------------------------------ 1 weekend
def weekend(e0, log):
    head("1 weekend: buy back Friday close, resell the same put Monday (fees $0.65 x 2 legs)")
    row("base", e0)
    rv = S.pct_change().rolling(20).std(); hv = rv > rv.rolling(252).median()
    ev = []
    for p in puts(log):
        for d in SESS[SESS.get_loc(p["f"]):SESS.get_loc(p["end"])]:
            m = nxt(d)
            if m is None or (m - d).days < 3 or d >= p["es"]:
                continue
            qF, qM = T.quote(d, "P", p["K"], p["exp"]), T.quote(m, "P", p["K"], p["exp"])
            if qF is None or qM is None:
                continue
            sf = surf_at(d, "P", (p["exp"] - d).days)
            dl = abs(nearest(sf, "strike", p["K"]).delta) if sf is not None else np.nan
            base_close = p["end"] == m and p["how"] != "expiry"         # base buys it back Monday anyway (+roll)
            q9 = None
            c = c5(m, p["exp"])
            if c is not None:
                q9 = q5(c, "09:45", "P", p["K"])
            for f, tag in ((0.5, "mid"), (0.0, "nat")):
                diff = (buy(qM, f) - buy(qF, f) - FEE / 100) if base_close else (sell(qM, f) - buy(qF, f) - 2 * FEE / 100)
                d9 = np.nan if q9 is None or base_close else sell(q9, f) - buy(qF, f) - 2 * FEE / 100
                ev.append(dict(d=d, m=m, tag=tag, usd=diff * 100 * p["n"], usd9=d9 * 100 * p["n"], ret=diff / p["K"],
                               ret9=d9 / p["K"], dl=dl, down=S[d] < S[nxt(d, -1)], hv=bool(hv.get(d, False)),
                               mv=mid(qM) - mid(qF)))
    ev = pd.DataFrame(ev)
    for tag in ("mid", "nat"):
        x = ev[ev.tag == tag]
        print(f" fills {tag}: weekends with an open put {len(x)}, gross weekend change in put mid {x.mv.mean() * 100:.1f}c/sh "
              f"(> 0 = the put gained value = loss avoided by closing)")
        for lab, msk in (("all", x.d == x.d), ("put delta >= 0.30", x.dl >= 0.30), ("put delta >= 0.40", x.dl >= 0.40),
                         ("Friday down", x.down), ("RV20 > 1y median", x.hv), ("delta>=0.30 & RV high", (x.dl >= 0.30) & x.hv)):
            y = x[msk]
            summary(f"{lab} (Mon close) per $ strike", y.ret, f"$ {y.usd.sum() / 1e3:8.1f}k")
            if tag == "mid":
                summary(f"{lab} (Mon 09:45) per $ strike", y.ret9, f"$ {y.usd9.sum() / 1e3:8.1f}k")
            row(f"wheel + {lab} {tag} (Mon close)", overlay(e0, y.set_index("m").usd))
            if tag == "mid":
                row(f"wheel + {lab} {tag} (Mon 09:45)", overlay(e0, y.dropna(subset=["usd9"]).set_index("m").usd9))


# ------------------------------------------------------------------ 2 gamma
def gamma_scores(g):
    sq = np.sqrt(g["T"]); d1 = (np.log(g.spot / g.strike) + 0.5 * g.iv ** 2 * g["T"]) / (g.iv * sq)
    m = (g.bid + g.ask) / 2
    gam = np.exp(-d1 ** 2 / 2) / np.sqrt(2 * np.pi) / (g.spot * g.iv * sq)
    sh = lambda x: vol.bs_price(g.spot * (1 - x), g.strike, g["T"], g.iv, "P") - m
    res = lambda y: y - np.polyval(np.polyfit(np.log(gam), y, 1), np.log(gam)) if len(g) > 2 else y * 0   # rich vs the strike curve
    return {"credit/gamma": m / gam, "credit/shock3": m / sh(0.03), "credit/shock5": m / sh(0.05), "max credit": m,
            "rich vs gamma curve": res(np.log(m)), "rich vs shock3 curve": res(np.log(m / sh(0.03)))}


CHOSEN = []


def gpick(score):
    def f(surf, dl, dte, rng, costs, *a, **k):
        r = BASEPICK(surf, dl, dte, rng, costs, *a, **k)
        if r is None or score is None or surf.right.iloc[0] != "P":
            return r
        g = surf[(surf.expiration == r.expiration) & surf.delta.abs().between(0.15, 0.25)]
        if g.empty:
            return r
        r = g.loc[gamma_scores(g)[score].idxmax()]
        CHOSEN.append(abs(r.delta)); return r
    return f


def gamma(e0):
    head("2 credit vs gamma: put among 0.15-0.25 delta at the same expiry")
    row("base (nearest 0.20)", e0)
    for sc in ("credit/gamma", "credit/shock3", "credit/shock5", "max credit", "rich vs gamma curve", "rich vs shock3 curve"):
        CHOSEN.clear(); WH.pick = gpick(sc)
        e, log = run()
        row(sc, e, f"mean delta {np.mean(CHOSEN):.3f} assigned {sum(l[1] == 'assigned' for l in log)}")
    WH.pick = BASEPICK


# ------------------------------------------------------------------ 3 defend
def defend(e0, log):
    head("3 threatened put: calendar / close / lower put vs hold, next session fill, P&L to the short's expiry")
    for th in (0.01, 0.0, -0.01):
        ev = []
        for p in puts(log):
            days = SESS[SESS.get_loc(p["f"]):SESS.get_loc(p["end"])]
            for d in days:
                f = nxt(d)
                if S[d] > p["K"] * (1 + th) or f is None or SESS.get_loc(p["es"]) - SESS.get_loc(d) < 2 or f >= p["end"]:
                    continue
                es, K, n = p["es"], p["K"], p["n"]
                if p["end"] < es:                                         # base left the put early (roll): hold-to-expiry P&L does not apply
                    break
                hold = -max(K - S[es], 0)
                qc = T.quote(f, "P", K, p["exp"])
                sf = surf_at(f, "P", (p["exp"] - f).days + 7, (p["exp"] - f).days + 4, (p["exp"] - f).days + 10)
                cal = low = np.nan
                if sf is not None and K in set(sf.strike):
                    r = sf[sf.strike == K].iloc[0]; qe = T.quote(es, "P", K, r.expiration)
                    if qe is not None:
                        cal = -(buy((r.bid, r.ask)) + FEE / 100) + sell(qe) - FEE / 100
                s0 = T.surface(f, "P", BT.rate[f])
                g = s0[s0.expiration == p["exp"]] if s0 is not None else None
                if g is not None and len(g):
                    r = nearest(g, "strike", K * 0.97)
                    low = -(buy((r.bid, r.ask)) + FEE / 100) + max(r.strike - S[es], 0)
                close = np.nan if qc is None else -(buy(qc) + FEE / 100) - hold
                ev.append(dict(es=es, n=n, K=K, close=close, cal=cal, low=low, hold=hold, itm=S[es] < K))
                break                                                     # first threat per put
        ev = pd.DataFrame(ev)
        print(f" threat = QQQ <= strike x {1 + th:.2f}: {len(ev)} puts, assigned at expiry if held {ev.itm.mean() * 100:.0f}%, "
              f"mean hold loss {(ev.hold / ev.K).mean() * 100:.2f}% of strike")
        for c in ("cal", "close", "low"):
            summary(f"{c} vs hold, per $ strike", ev[c] / ev.K,
                    f"2020-22 {(ev[c] / ev.K)[ev.es < '2023'].mean() * 100:6.2f}% 2023+ {(ev[c] / ev.K)[ev.es >= '2023'].mean() * 100:6.2f}%")
            row(f"wheel + {c} (th {th:+.2f})", overlay(e0, ev.dropna(subset=[c]).set_index("es")[c] * 100 * ev.dropna(subset=[c]).n.values))


# ------------------------------------------------------------------ 4 backspread
def backsp(e0):
    head("4 call backspread vs bull call spread after a selloff, ~30d, per $ max loss, held to expiry")
    row("base", e0)
    for lab, k, drop in (("-5% in 5", 5, -0.05), ("-8% in 10", 10, -0.08), ("-3% in 5", 5, -0.03)):
        ev, busy = [], None
        for d in SESS[k:-1]:
            if busy is not None and d <= busy or S[d] / S[nxt(d, -k)] - 1 > drop:
                continue
            f = nxt(d); g = surf_at(f, "C", 30, 20, 45)
            if g is None:
                continue
            a, b = nearest(g, "delta", 0.50), nearest(g, "delta", 0.25)
            if b.strike <= a.strike:
                continue
            if pd.Timestamp(a.expiration) > SESS[-1]:   # expiry past the data end: no settlement close
                continue
            es = exp_s(a.expiration); ST = S[es]; busy = es
            for fl, tag in ((0.5, "mid"), (0.0, "nat")):
                cb = 2 * buy((b.bid, b.ask), fl) - sell((a.bid, a.ask), fl) + 3 * FEE / 100
                cu = buy((a.bid, a.ask), fl) - sell((b.bid, b.ask), fl) + 2 * FEE / 100
                Lb, Lu = b.strike - a.strike + cb, cu
                pb = -max(ST - a.strike, 0) + 2 * max(ST - b.strike, 0) - cb
                pu = max(ST - a.strike, 0) - max(ST - b.strike, 0) - cu
                ev.append(dict(es=es, tag=tag, rb=pb / Lb, ru=pu / Lu, mv=ST / S[f] - 1, eq=e0[f]))
        ev = pd.DataFrame(ev)
        if ev.empty:
            continue
        for tag in ("mid", "nat"):
            x = ev[ev.tag == tag]
            print(f" trigger {lab}, fills {tag}: {len(x)} trades")
            summary("backspread per $ max loss", x.rb); summary("bull call per $ max loss", x.ru)
            for blab, m in (("QQQ to expiry < 0", x.mv < 0), ("0..+5%", x.mv.between(0, .05)), ("+5..+10%", x.mv.between(.05, .10)), ("> +10%", x.mv > .10)):
                print(f"    {blab:18s} n {m.sum():3d} backspread {x.rb[m].mean() * 100:7.1f}% bull {x.ru[m].mean() * 100:7.1f}%")
            if tag == "mid":
                for c, nm in (("rb", "backspread"), ("ru", "bull call")):
                    row(f"wheel + {nm} {lab} (2% risk)", overlay(e0, x.set_index("es")[c] * 0.02 * x["eq"].values))


# ------------------------------------------------------------------ 5 trailing put
def phases(log):
    out, a = [], None
    for l in log:
        if l[1] == "assigned" and a is None:
            a = l[0]
        elif l[1] == "called away" and a is not None:
            out.append((a, l[0])); a = None
    if a is not None:
        out.append((a, SESS[-1]))
    return out


def hedge(ph, n_of, otm, step, fixed_k=False, mult=1.0):
    """Daily $ P&L of a long-put hedge over share phases. Returns (pnl Series, net premium paid, n buys)."""
    pnl, prem, nb = {}, 0.0, 0
    for a, z in ph:
        n = n_of[a] * mult; pos = None; prev = 0.0; K0 = None
        for d in SESS[SESS.get_loc(a):SESS.get_loc(z) + 1]:
            cf = 0.0
            if pos and d >= pos["es"]:
                cf += max(pos["K"] - S[d], 0) * 100 * n; pos = None
            if pos and step and S[d] >= pos["ref"] * (1 + step) and d < z:
                q = T.quote(d, "P", pos["K"], pos["exp"])
                if q is not None:
                    v = (sell(q) - FEE / 100) * 100 * n; cf += v; prem -= v; pos = None
            if pos is None and d < z:
                g = surf_at(d, "P", 30, 20, 45)
                if g is not None:
                    r = nearest(g, "strike", K0 if fixed_k and K0 else S[d] * (1 - otm)); K0 = K0 or r.strike
                    c = (buy((r.bid, r.ask)) + FEE / 100) * 100 * n; cf -= c; prem += c; nb += 1
                    xe = pd.Timestamp(r.expiration)                   # past the data end: sold at the last close's quote, not settled at intrinsic
                    pos = dict(K=r.strike, exp=r.expiration, es=xe if xe > SESS[-1] else exp_s(r.expiration), ref=S[d])
            if pos and d == z:                                            # phase over: sell the put
                q = T.quote(d, "P", pos["K"], pos["exp"])
                v = ((sell(q) - FEE / 100) if q else max(pos["K"] - S[d], 0)) * 100 * n; cf += v; prem -= v; pos = None
            val = 0.0
            if pos:
                q = T.quote(d, "P", pos["K"], pos["exp"])
                if q:
                    pos["v"] = mid(q) * 100 * n
                val = pos.get("v", max(pos["K"] - S[d], 0) * 100 * n)     # quote gap (e.g. 2023-12-27/28): carry the last mark
            pnl[d] = pnl.get(d, 0) + val - prev + cf; prev = val
    return pd.Series(pnl), prem, nb


def trail(e0, log):
    head("5 trailing protective put on assigned shares vs fixed strike at the same net premium")
    row("base", e0)
    ph = phases(log)
    n_of = {}
    for a, _ in ph:                                                      # contracts = shares / 100 at assignment
        i = max(j for j, l in enumerate(log) if l[1] == "sold P" and l[0] <= a); n_of[a] = log[i][5]
    print(f"  share phases {len(ph)}, sessions in shares {sum(SESS.get_loc(z) - SESS.get_loc(a) for a, z in ph)}")
    for otm in (0.05, 0.03):
        for step in (0.02, 0.03, 0.05):
            p_t, prem_t, nb = hedge(ph, n_of, otm, step)
            p_f, prem_f, _ = hedge(ph, n_of, otm, 0, fixed_k=True)
            m = prem_t / prem_f if prem_f > 0 else 1.0
            p_fm, _, _ = hedge(ph, n_of, otm, 0, fixed_k=True, mult=m)
            row(f"trail {otm:.0%} OTM step {step:.0%}", overlay(e0, p_t), f"net prem ${prem_t / 1e3:.0f}k buys {nb} hedge P&L ${p_t.sum() / 1e3:.0f}k")
            row(f"  fixed {otm:.0%} OTM x{m:.2f} (same premium)", overlay(e0, p_fm), f"hedge P&L ${p_fm.sum() / 1e3:.0f}k")
        row(f"  fixed {otm:.0%} OTM x1", overlay(e0, p_f), f"net prem ${prem_f / 1e3:.0f}k hedge P&L ${p_f.sum() / 1e3:.0f}k")


# ------------------------------------------------------------------ 6 earnings gap breakout
def egap(e0):
    print("\n== 6 gap + first-hour breakout in the gap's direction: ATM / 1.5% OTM debit spread, 4-10d, entry at the break")
    rx = set()
    for k in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL"):
        er = data.earnings(k)
        for _, r in er.iterrows():
            d = pd.Timestamp(r.report_date)
            if d < SESS[0] or d > SESS[-1]:
                continue
            i = np.searchsorted(SESS, d)
            i = i if r.when == "BeforeMarket" and i < len(SESS) and SESS[i] == d else i + (i < len(SESS) and SESS[i] == d)
            if i < len(SESS):
                rx.add(SESS[i])
    ev = []
    for d in SESS[1:]:
        b, b0 = bars5(d), bars5(nxt(d, -1))
        if b is None or b0 is None or "10:25" not in b.index:
            continue
        gap = b.open.iloc[0] / b0.close.iloc[-1] - 1
        if abs(gap) < 0.005:
            continue
        fh = b.loc[:"10:25"]; H, L = fh.high.max(), fh.low.min(); sgn = np.sign(gap)
        brk = b.loc["10:30":"14:55"]
        hit = brk[(brk.close > H) if sgn > 0 else (brk.close < L)]
        if hit.empty:
            continue
        t0 = (pd.Timestamp(f"2000-01-01 {hit.index[0]}") + pd.Timedelta(minutes=5)).strftime("%H:%M"); S0 = hit.close.iloc[0]
        fs = [(abs((pd.Timestamp(p.stem[9:]) - d).days - 7), p) for p in c5_files(d) if 4 <= (pd.Timestamp(p.stem[9:]) - d).days <= 10]
        if not fs:
            continue
        exp = pd.Timestamp(min(fs)[1].stem[9:]); q = c5(d, exp)
        right = "C" if sgn > 0 else "P"
        ks = np.sort(q[(q.right == right) & (q.hm == t0)].strike.unique())
        if len(ks) < 2:
            continue
        k1 = ks[np.abs(ks - S0).argmin()]; k2 = ks[np.abs(ks - S0 * (1 + sgn * 0.015)).argmin()]
        a1, a2 = q5(q, t0, right, k1), q5(q, t0, right, k2)
        z1, z2 = q5(q, "15:55", right, k1), q5(q, "15:55", right, k2)
        n1 = nxt(d); y1 = T.quote(n1, right, k1, exp) if n1 is not None else None; y2 = T.quote(n1, right, k2, exp) if n1 is not None else None
        if None in (a1, a2) or k1 == k2:
            continue
        r = dict(d=d, earn=d in rx, gap=gap, mv=sgn * (b.close.iloc[-1] / S0 - 1))
        for fl, tag in ((0.5, "mid"), (0.0, "nat")):
            deb = buy(a1, fl) - sell(a2, fl) + 2 * FEE / 100
            if deb <= 0:
                continue
            r[f"day_{tag}"] = (sell(z1, fl) - buy(z2, fl) - 2 * FEE / 100) / deb - 1 if z1 and z2 else np.nan
            r[f"nxt_{tag}"] = (sell(y1, fl) - buy(y2, fl) - 2 * FEE / 100) / deb - 1 if y1 and y2 else np.nan
        ev.append(r)
    ev = pd.DataFrame(ev)
    print(f"  mega-cap reaction sessions {len(rx)}; gap days with a breakout and quotes {len(ev)} (earnings {ev.earn.sum()})")
    for lab, x in (("earnings gap", ev[ev.earn]), ("ordinary gap", ev[~ev.earn])):
        print(f" {lab}: QQQ entry->close in gap direction {x.mv.mean() * 100:.2f}% (t {tstat(x.mv):.2f})")
        for c in ("day_mid", "day_nat", "nxt_mid", "nxt_nat"):
            summary(f"{c} per $ debit", x[c], f"2020-22 {x[c][x.d < '2023'].mean() * 100:6.1f}% 2023+ {x[c][x.d >= '2023'].mean() * 100:6.1f}%")


# ------------------------------------------------------------------ 7 blackout close
def blk(e0):
    head("7 buy back an open put when the earnings blackout starts, restart after it (buy-back fee $0.65)")
    row("base (let it run)", e0)
    WH.BLKX = BLK & ~BLK.shift(1, fill_value=False)
    for loss, lab in ((False, "close all"), (True, "close only losing")):
        WH.BLKX_LOSS = loss
        e, log = run()
        row(lab, e, f"closed {sum(l[1] == 'blk' for l in log)} assigned {sum(l[1] == 'assigned' for l in log)}")
    WH.BLKX, WH.BLKX_LOSS = None, False


# ------------------------------------------------------------------ 8 daytime vs overnight
def spread_at(q, hm, S0, d, exp, rate):
    g = q[(q.hm == hm) & (q.right == "P")]
    if g.empty:
        return None
    Ty = ((exp + pd.Timedelta(hours=16)) - pd.Timestamp(f"{d:%Y-%m-%d} {hm}")).total_seconds() / vol.YEAR_SECONDS
    iv = vol.implied_vol((g.bid + g.ask) / 2, S0, g.strike, Ty, "P", rate)
    dl = np.abs(vol.bs_delta(S0, g.strike, Ty, np.nan_to_num(iv, nan=0.3), "P", rate))
    g = g.assign(dl=dl)[np.isfinite(iv)]
    if g.empty:
        return None
    a, b = nearest(g, "dl", 0.20), nearest(g, "dl", 0.10)
    return None if b.strike >= a.strike else (a.strike, b.strike)


def day(e0):
    print("\n== 8 7d 0.20/0.10 put spread: daytime (10:00 -> 15:55) vs overnight (15:55 -> next 10:00), per $ max loss, fees 4 x $0.65")
    ev = []
    for d in SESS[:-1]:
        fs = [(abs((pd.Timestamp(p.stem[9:]) - d).days - 7), p) for p in c5_files(d) if 5 <= (pd.Timestamp(p.stem[9:]) - d).days <= 10]
        b, n1 = bars5(d), nxt(d)
        if not fs or b is None or "09:55" not in b.index:
            continue
        exp = pd.Timestamp(min(fs)[1].stem[9:]); q = c5(d, exp)
        r = dict(d=d)
        for lab, h0, h1, q1, b1 in (("day", "10:00", "15:55", q, b), ("night", "15:55", "10:00", c5(n1, exp), bars5(n1))):
            if q1 is None or b1 is None or "09:55" not in b1.index:
                continue
            S0 = b.loc["09:55"].close if h0 == "10:00" else b.loc[:"15:50"].close.iloc[-1]   # bar ending 15:55, not the 16:00 close
            ks = spread_at(q, h0, S0, d, exp, BT.rate[d])
            if ks is None:
                continue
            o = [q5(q, h0, "P", k) for k in ks]; c = [q5(q1, h1, "P", k) for k in ks]
            if None in o or None in c:
                continue
            for fl, tag in ((0.5, "mid"), (0.0, "nat")):
                cr = sell(o[0], fl) - buy(o[1], fl)
                pnl = cr - (buy(c[0], fl) - sell(c[1], fl)) - 4 * FEE / 100
                r[f"{lab}_{tag}"] = pnl / (ks[0] - ks[1] - cr)
        ev.append(r)
    ev = pd.DataFrame(ev)
    for c in ("day_mid", "night_mid", "day_nat", "night_nat"):
        if c in ev:
            x = ev[c].dropna()
            summary(c, x, f"2020-22 {x[ev.d < '2023'].mean() * 100:6.2f}% 2023+ {x[ev.d >= '2023'].mean() * 100:6.2f}% sum/yr {x.sum() / 6.8 * 100:6.1f}%")
    both = ev.dropna(subset=["day_mid", "night_mid"])
    summary("day - night (paired, mid)", both.day_mid - both.night_mid)


# ------------------------------------------------------------------ 9 premium floor
def floor(e0):
    head("9 skip a new put while (ask - bid + 2 x $0.65) / mid > x (retry next session)")
    row("base", e0)
    for x in (0.03, 0.05, 0.08, 0.12, 0.20):
        sk = []

        def f(surf, dl, dte, rng, costs, *a, x=x, **k):
            r = BASEPICK(surf, dl, dte, rng, costs, *a, **k)
            if r is not None and surf.right.iloc[0] == "P" and (r.ask - r.bid + 2 * FEE / 100) / ((r.ask + r.bid) / 2) > x:
                sk.append(r.name); return None
            return r
        WH.pick = f
        e, log = run()
        row(f"floor {x:.0%}", e, f"skipped picks {len(sk)} puts sold {sum(l[1] == 'sold P' for l in log)}")
    WH.pick = BASEPICK


# ------------------------------------------------------------------ 10 bear put spread reset
def bps_sleeve(e0, reset, otm=(0.03, 0.10), notion=0.5):
    pnl, pos, prev, ev = {}, None, 0.0, []
    for d in SESS:
        cf = 0.0
        if pos and d >= pos["es"]:
            cf += (max(pos["k1"] - S[d], 0) - max(pos["k2"] - S[d], 0)) * 100 * pos["n"]; pos = None
        if pos and reset and SESS.get_loc(pos["es"]) - SESS.get_loc(d) >= 3:
            q1, q2 = T.quote(d, "P", pos["k1"], pos["exp"]), T.quote(d, "P", pos["k2"], pos["exp"])
            if q1 and q2 and mid(q1) - mid(q2) >= reset * (pos["k1"] - pos["k2"]):
                v = (sell(q1) - buy(q2) - 2 * FEE / 100) * 100 * pos["n"]
                hold = (max(pos["k1"] - S[pos["es"]], 0) - max(pos["k2"] - S[pos["es"]], 0)) * 100 * pos["n"]
                ev.append(dict(d=d, take=v, hold=hold)); cf += v; pos = None
        if pos is None and d < SESS[-3]:
            g = surf_at(d, "P", 30, 20, 45)
            if g is not None:
                a, b = nearest(g, "strike", S[d] * (1 - otm[0])), nearest(g, "strike", S[d] * (1 - otm[1]))
                n = notion * e0[d] / (100 * S[d])
                cf -= (buy((a.bid, a.ask)) - sell((b.bid, b.ask)) + 2 * FEE / 100) * 100 * n
                pos = dict(k1=a.strike, k2=b.strike, exp=a.expiration, es=exp_s(a.expiration), n=n)
        val = 0.0
        if pos:
            q1, q2 = T.quote(d, "P", pos["k1"], pos["exp"]), T.quote(d, "P", pos["k2"], pos["exp"])
            if q1 and q2:
                pos["v"] = (mid(q1) - mid(q2)) * 100 * pos["n"]
            val = pos.get("v", (max(pos["k1"] - S[d], 0) - max(pos["k2"] - S[d], 0)) * 100 * pos["n"])   # quote gap: carry the last mark
        pnl[d] = val - prev + cf; prev = val
    return pd.Series(pnl), pd.DataFrame(ev)


def bps(e0):
    head("10 bear put spread hedge (0.5x notional, 30d, 3% / 10% OTM): hold to expiry vs reset near max value")
    row("base", e0)
    p0, _ = bps_sleeve(e0, None)
    row("+ spread, hold to expiry", overlay(e0, p0), f"sleeve P&L ${p0.sum() / 1e3:.0f}k")
    for x in (0.6, 0.7, 0.8, 0.9):
        p, ev = bps_sleeve(e0, x)
        extra = f"sleeve P&L ${p.sum() / 1e3:.0f}k resets {len(ev)}"
        if len(ev):
            extra += f" take ${ev["take"].sum() / 1e3:.0f}k vs that spread held ${ev["hold"].sum() / 1e3:.0f}k ({', '.join(f'{d:%Y-%m}' for d in ev.d[:8])})"
        row(f"+ spread, reset at {x:.0%} of width", overlay(e0, p), extra)


def main():
    global BT, T, S, SESS, BLK, CALLS, BASEPICK
    what = sys.argv[1:] or ["weekend", "gamma", "defend", "backsp", "trail", "egap", "blk", "day", "floor", "bps"]
    BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    T = BT.t["QQQ"]; S = T.close
    SESS = pd.DatetimeIndex([d for d in BT.sessions if d in S.index])
    BASEPICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(SESS)
    CALLS = WH.rules(BT, "QQQ")["down+intra"]
    e0, log = run()
    for w in what:
        globals()[w](*((e0, log) if w in ("weekend", "defend", "trail") else (e0,)))


if __name__ == "__main__":
    main()

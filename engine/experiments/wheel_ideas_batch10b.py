"""Batch 10: 30 add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12, no fees (as the base).
In-path rules go through hooks patched into wheel(): choose (strike pick / skip), early (daily buy-backs), size (lots),
offc (off-signal calls). Overlays (hedges, sleeves) are marked at mid from the QQQ/TLT EOD chains (intrinsic when a
quote is missing or at expiry) and added in dollars to the wheel's equity; they don't change the wheel's sizing.
Usage: python -m engine.experiments.wheel_ideas_batch10b [ideas...]   (ideas = 1..30 as numbers; default all)."""
import dataclasses
import inspect
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from engine.vol import _ncdf

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

CAP = 1e6
SRC = inspect.getsource(WH.wheel)
REP = [
    # after this close is booked: buy-backs filled at the next session's quote must not reach eq[d] (look-ahead in the mark)
    ('''        att["idle"][d] = cash - ''',
     '''        short, cash = early(t, bt, d, i, sess, short, cash, log, S, calls, att, eq)
        att["idle"][d] = cash - '''),
    ('right = ("C" if (rt or calls.get(d, False))', 'right = ("C" if (rt or calls.get(d, False) or offc(d))'),
    ("row = pick(t.surface(f, right, bt.rate[f]), dl,", "row = choose10(d, f, right, S, log, calls, t.surface(f, right, bt.rate[f]), dl,"),
    ("lev) * cash // (row.strike * 100))", "lev) * cash // (row.strike * 100)); n = size(d, n, row) if right == \"P\" else n"),
    ("spot=S[f], iv=row.iv, day=f)", "spot=S[f], iv=row.iv, day=f, tag=TAG[0])"),
    ('log.append((f, "sold " + right, row.strike, row.bid, row.expiration))',
     'log.append((f, "sold " + right, row.strike, row.bid, row.expiration, n, row.ask, d))'),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)

M, TAG, ST = {}, [None], {}          # run flags, tag of the contract being sold, per-run state
BT = PICK = BLK = None
mid = lambda r: (r.bid + r.ask) / 2
_ev = Path(__file__).with_name("event_straddles.py").read_text()
CPI, FOMC = (pd.to_datetime(re.search(k + r' = """(.*?)"""', _ev, re.S).group(1).split()) for k in ("CPI", "FOMC"))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def sess_after(d, k=1):
    i = np.searchsorted(BT.sessions, d, side="right") - 1
    return BT.sessions[min(i + k, len(BT.sessions) - 1)]


def nsess(a, b):
    """Sessions from a to b (b's session = the last one on or before b)."""
    return int(np.searchsorted(BT.sessions, b, side="right") - np.searchsorted(BT.sessions, a, side="right"))


def emp_payoff(d, h, m, right):
    """Mean payoff per $ spot of a put (call) struck at m x spot over h sessions, from QQQ's past h-session returns
    (all history before d, starting 2019). shortcut: overlapping windows, ~1.2-8 years of data; longer history would help."""
    c = BT.t["QQQ"].close
    g = (c / c.shift(h)).loc[:d].dropna().to_numpy()
    if len(g) < 250:
        return np.nan
    return np.maximum(m - g, 0).mean() if right == "P" else np.maximum(g - m, 0).mean()


def quote(tk, d, right, k, exp):
    s = BT.t[tk].surface(d, right, BT.rate[d])
    m = s[(s.strike == k) & (s.expiration == exp)] if s is not None else []
    return m.iloc[0] if len(m) else None


def val(tk, d, right, k, exp):
    """Mid, or intrinsic at/after expiry or when the quote is missing (deep-ITM legs drop out of EOD chains)."""
    S = BT.t[tk].close[d]
    intr = max(k - S, 0) if right == "P" else max(S - k, 0)
    if d >= exp:
        return intr
    q = quote(tk, d, right, k, exp)
    return max(mid(q), intr) if q is not None else intr


# ---------------------------------------------------------------- hooks
def offc(d):
    return "offc" in M


def choose10(d, f, right, S, log, calls, surf, dl, dte, band, costs):
    TAG[0] = None
    if right == "C":
        if "offc" in M and not calls.get(d, False):
            dl, band, TAG[0] = M["offc"], (M["offc"] - 0.1, M["offc"] + 0.1), "off"
        if "cdelta" in M:
            dl, band = M["cdelta"], (M["cdelta"] - 0.1, M["cdelta"] + 0.1)
        row = PICK(surf, dl, M.get("cdte", dte), band, costs)
        if row is not None and "fgain" in M and TAG[0] is None:            # 4: credit must cover the expected forgone gain
            h = nsess(f, row.expiration)
            fg = emp_payoff(f, h, row.strike / row.spot, "C") * row.spot
            ST.setdefault("fg", []).append((mid(row), fg))
            if np.isfinite(fg) and mid(row) < M["fgain"] * fg:
                return None
        return row
    last = log[-1] if log else (None, None)
    if "delay" in M and last[1] == "called away" and last[0] == d:          # 9
        k = next(l[2] for l in reversed(log) if l[1] == "sold C")
        if S[d] / k - 1 >= M["delay"]:
            ST.setdefault("delayed", []).append(d)
            return None
    if "miss" in M and last[1] == "rolled":                                 # 30
        if M["miss"] == "retry" and last[0] == d:
            ST.setdefault("missed", []).append(d)
            return None
        if M["miss"] == "skip":
            exp = next(l[4] for l in reversed(log) if l[1] == "sold P")
            if f < exp:
                ST.setdefault("missed", []).append(d) if last[0] == d else None
                return None
    row = PICK(surf, dl, dte, band, costs)
    if row is None:
        return None
    g = surf[(surf.expiration == row.expiration) & ((surf.ask - surf.bid) <= costs.max_spread_pct * mid(surf) + 0.05)]
    if "credit" in M:                                                       # 2: closest to a credit / strike target
        c = g[(g.delta.abs() >= 0.10) & (g.delta.abs() <= 0.30) & (mid(g) / g.strike >= M["credit"])]
        if c.empty:
            return None
        row = c.loc[(mid(c) / c.strike).idxmin()]
    if "fwd" in M:                                                          # 5: delta off the parity forward
        cs = BT.t["QQQ"].surface(f, "C", BT.rate[f])
        cs = cs[cs.expiration == row.expiration].set_index("strike") if cs is not None else None
        ps = g.set_index("strike")
        ks = ps.index.intersection(cs.index) if cs is not None else []
        if len(ks):
            dif = mid(cs.loc[ks]) - mid(ps.loc[ks]); k0 = (dif.abs()).idxmin()
            T, r = row["T"], BT.rate[f]
            F = k0 + np.exp(r * T) * dif[k0]
            d1 = (np.log(F / g.strike) + 0.5 * g.iv ** 2 * T) / (g.iv * T ** .5)
            dB = pd.Series(-np.exp(-r * T) * _ncdf(-d1), index=g.index)
            new = g.loc[(dB + dl).abs().idxmin()]
            ST.setdefault("fwd", []).append((F / row.spot - 1, new.strike != row.strike))
            row = new
    if "dprem" in M or "volg" in M:                                         # 1: price of downside vs its forecast
        h = nsess(f, row.expiration)
        fc = emp_payoff(f, h, row.strike / row.spot, "P")
        x = mid(row) / row.spot / fc if "dprem" in M else row.iv
        hist = ST.setdefault("gate", [])
        skip = np.isfinite(x) and len(hist) >= 20 and x < np.quantile(hist, M.get("dprem", M.get("volg")))
        if np.isfinite(x):
            hist.append(x)
        if skip:
            ST["skips"] = ST.get("skips", 0) + 1
            return None
    TAG[0] = None
    return row


def early(t, bt, d, i, sess, short, cash, log, S, calls, att, eq):
    a = att["shares"] + att["interest"]
    ST.setdefault("opt", []).append((eq[sess[i - 1]] if i else CAP) - CAP - ST.get("a_prev", 0.0))  # 27: option P&L to date
    ST["a_prev"] = a
    if short is None or i + 1 >= len(sess) or sess[i + 1] in t.splits:
        return short, cash
    nx = lambda: quote("QQQ", sess[i + 1], short["right"], short["strike"], short["expiration"])
    if short["right"] == "C":
        why = ("gave way" if short.get("tag") == "off" and calls.get(d, False) else
               "closed 21d" if "cdte" in M and (short["expiration"] - d).days <= M["cclose"] else None)
        if why and (q := nx()) is not None:
            cash -= mid(q) * 100 * short["n"]; log.append((d, why)); short = None
        return short, cash
    k = short["strike"]
    short["br"] = short.get("br", False) or S[d] < k
    if "shallow" in M and S[d] < k and i + M["shallow"] < len(sess) and sess[i + M["shallow"]] == short["exp_s"]:   # 8
        q = quote("QQQ", d, "P", k, short["expiration"])
        if q is not None and q.ask < short["bid"]:
            cash -= mid(q) * 100 * short["n"]; log.append((d, "bought ITM", k / S[d] - 1)); short = None
            return short, cash
    if "scratch" in M and short["br"]:                                                                              # 10
        q = quote("QQQ", d, "P", k, short["expiration"])
        if q is not None and q.ask <= M["scratch"] * short["bid"] and (qf := nx()) is not None:
            cash -= mid(qf) * 100 * short["n"]; log.append((d, "scratched")); short = None
    return short, cash


def size(d, n, row):
    if "qceil" in M:                                                        # 28: lot ceiling frozen per quarter
        key = (d.year, (d.month - 1) // 3)
        if ST.get("qkey") != key:
            ST["qkey"], ST["qn"] = key, n
        n = min(n, ST["qn"])
    if "optloss" in M and len(ST["opt"]) > 60:                              # 27: option P&L over 60 sessions
        o = ST["opt"]
        if o[-1] - o[-61] < -M["optloss"] * (CAP + o[-1]):
            n = max(n - 1, 0); ST["cut"] = ST.get("cut", 0) + 1
    return n


# ---------------------------------------------------------------- runs
def run(name, cap=CAP, quiet=False, lev=1.0, dte=7, wing=None, **kw):
    global CAP
    CAP = cap
    M.clear(); M.update(kw); ST.clear()
    e, log = WH.wheel(BT, "QQQ", WH.rules(BT, "QQQ")["down+intra"], True, pd_=0.20, dte=dte, exp_same=True, cd=0.5, cap=cap,
                      puts=~BLK, fill=0.5, lev=lev, wing=wing)
    if not quiet:
        show(name, e, log)
    return e, log


def show(name, e, log=None, extra=""):
    s = WH.stats(e)
    n = {k: sum(l[1] == k for l in log) for k in ("sold P", "assigned", "called away")} if log else {}
    print(f"{name:44s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} "
          f"{s['cagr 2023+'] * 100:6.2f}  {' '.join(f'{k} {v}' for k, v in n.items())} {extra}", flush=True)
    return s


def puts_of(log):
    """Put sales: (fill day, strike, mid, exp, n, end) with end = the session the put stopped being open."""
    out = []
    for j, l in enumerate(log):
        if l[1] != "sold P":
            continue
        end = sess_after(l[4], 0)
        for m in log[j + 1:]:
            if m[1] in ("assigned", "rolled", "bought ITM", "scratched") or m[1].startswith("sold"):
                end = min(end, m[0] if m[1] not in ("rolled", "scratched") else sess_after(m[0])); break
        out.append(dict(f=l[0], k=l[2], mid=(l[3] + l[6]) / 2, exp=l[4], n=l[5], end=end, d=l[7]))
    return out


def book(trades, idx):
    """Dollar P&L series of option trades (tk, right, k, exp, q signed contracts, d0 entry close, d1 exit close), mid fills."""
    tot = pd.Series(0.0, idx)
    for tr in trades:
        days = idx[(idx >= tr["d0"]) & (idx <= tr["d1"])]
        if not len(days):
            continue
        v = np.array([val(tr.get("tk", "QQQ"), d, tr["right"], tr["k"], tr["exp"]) for d in days])
        tot = tot.add(pd.Series(tr["q"] * 100 * (v - v[0]), days).reindex(idx).ffill().fillna(0))
    return tot


def leg(d, right, target, dte, tk="QQQ", by="delta"):
    """Contract nearest target (delta, or strike/spot when by='m') in the expiry nearest dte, liquid rows only."""
    s = BT.t[tk].surface(d, right, BT.rate[d])
    if s is None or s.empty:
        return None
    u = s.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    g = s[(s.dte == e) & ((s.ask - s.bid) <= 0.10 * mid(s) + 0.05)]
    if g.empty:
        return None
    x = g.delta.abs() if by == "delta" else g.strike / g.spot
    return g.loc[(x - target).abs().idxmin()]


def eq_plus(e, ov):
    return e + ov.reindex(e.index).fillna(0)


# ---------------------------------------------------------------- 1-6 strike selection
def strikes(e0, log0):
    print("\n-- 1 downside premium vs empirical downside forecast (skip puts below the q-quantile of past values)")
    for q in (0.1, 0.2, 0.3):
        e, l = run(f"premium/forecast skip < q{q:.1f}", quiet=True, dprem=q); show(f"premium/forecast skip < q{q:.1f}", e, l, f"skips {ST.get('skips', 0)}")
        e, l = run(f"put IV skip < q{q:.1f}", quiet=True, volg=q); show(f"put IV (overall vol) skip < q{q:.1f}", e, l, f"skips {ST.get('skips', 0)}")
    cr = np.array([p["mid"] / p["k"] for p in puts_of(log0)])
    print(f"\n-- 2 credit per $ collateral target (base 0.20-delta credit/strike p25/50/75 "
          f"{np.percentile(cr, 25) * 100:.3f}/{np.median(cr) * 100:.3f}/{np.percentile(cr, 75) * 100:.3f}%)")
    for c in np.percentile(cr, [25, 50, 75]):
        e, l = run(f"credit >= {c * 100:.3f}% in 0.10-0.30 delta", credit=c)
        p = puts_of(l)
        print(f"    mean credit {np.mean([x['mid'] / x['k'] for x in p]) * 100:.3f}% (base {cr.mean() * 100:.3f}%), mean strike/spot "
              f"{np.mean([x['k'] / BT.t['QQQ'].close[x['f']] for x in p]):.4f} (base {np.mean([x['k'] / BT.t['QQQ'].close[x['f']] for x in puts_of(log0)]):.4f})")
    print("\n-- 3 blend two strikes to hit 0.20 delta: delta error of the nearest strike")
    err, gap = [], []
    for p in puts_of(log0):
        s = BT.t["QQQ"].surface(p["f"], "P", BT.rate[p["f"]]); g = s[s.expiration == p["exp"]].sort_values("strike")
        dlt = g.delta.abs().to_numpy(); j = np.where(g.strike.to_numpy() == p["k"])[0]
        if len(j):
            err.append(abs(dlt[j[0]] - 0.20)); gap.append(np.median(np.diff(dlt)))
    print(f"    |delta - 0.20| of the pick: mean {np.mean(err):.4f}, p90 {np.percentile(err, 90):.4f}; delta step between strikes "
          f"median {np.median(gap):.4f} -> a 2-strike blend removes at most ~{np.mean(err):.3f} delta per lot (premium ~{np.mean(err) / 0.2 * 100:.1f}% of credit)")
    print("\n-- 4 covered call only when credit >= x times the expected forgone upside (comparable past weeks)")
    for x in (0.5, 1.0, 1.5):
        e, l = run(f"call if credit >= {x} x forgone gain", fgain=x)
        fg = np.array(ST.get("fg", []))
        print(f"    calls asked {len(fg)}, credit/forgone median {np.median(fg[:, 0] / fg[:, 1]):.2f}, sold {sum(1 for z in l if z[1] == 'sold C')}")
    print("\n-- 5 strike by Black-76 delta off the parity forward (vs spot BS delta)")
    e, l = run("forward-delta 0.20 put", fwd=1)
    fw = np.array(ST.get("fwd", []))
    print(f"    forward vs spot mean {fw[:, 0].mean() * 100:.3f}%, strike differs on {fw[:, 1].mean() * 100:.0f}% of puts")
    print("\n-- 6 off-signal far call that gives way to the 0.50 call signal (vs leaving those days uncovered = base)")
    for dl in (0.05, 0.10):
        e, l = run(f"off-signal {dl:.2f} call, give way on signal", offc=dl)
        print(f"    gave way {sum(1 for z in l if z[1] == 'gave way')}")


# ---------------------------------------------------------------- 7-10 rolls and assignments
def rolls(e0, log0):
    idx = e0.index
    print("\n-- 7 30d 3%-OTM put hedge (x0.5 of the put lots) bought with each put when none is open; at assignment carry vs sell")
    ps = puts_of(log0)
    assigned = {l[0] for l in log0 if l[1] == "assigned"}
    for mode in ("carry", "sell"):
        tr, until = [], idx[0]
        for p in ps:
            if p["f"] < until:
                continue
            h = leg(p["f"], "P", 0.97, 30, by="m")
            if h is None:
                continue
            d1 = sess_after(h.expiration, 0)
            a = next((x for x in sorted(assigned) if p["f"] <= x <= d1), None)
            if mode == "sell" and a is not None:
                d1 = a
            tr.append(dict(right="P", k=h.strike, exp=h.expiration, q=0.5 * p["n"], d0=p["f"], d1=d1)); until = d1
        ov = book(tr, idx)
        show(f"wheel + hedge, {mode} at assignment", eq_plus(e0, ov), None, f"hedges {len(tr)} net {ov.iloc[-1] / CAP * 100:+.1f}% of start")
    print("\n-- 8 buy back a put ITM near expiry when it costs less than its credit, stay in cash")
    for lag in (1, 2):
        e, l = run(f"shallow ITM buy-back {lag} session(s) before expiry", shallow=lag)
        b = [z[2] for z in l if z[1] == "bought ITM"]
        print(f"    bought {len(b)}, mean depth {np.mean(b) * 100 if b else 0:.2f}% ITM")
    print("\n-- 9 delay the first put one session after a large call-away")
    for x in (0.01, 0.02, 0.03):
        e, l = run(f"delay after call-away >= {x * 100:.0f}% over strike", delay=x)
        dd = ST.get("delayed", [])
        if dd:
            S = BT.t["QQQ"].close
            mv = [S[sess_after(d)] / S[d] - 1 for d in dd]
            print(f"    delayed {len(dd)}, QQQ move over the wait mean {np.mean(mv) * 100:+.2f}% (t {tstat(mv):.2f})")
    print("\n-- 10 scratch a put after a strike breach once its ask is back to the entry premium")
    for c in (1.0, 1.1, 1.25):
        e, l = run(f"scratch at ask <= {c} x premium", scratch=c)
        print(f"    scratched {sum(1 for z in l if z[1] == 'scratched')}")


# ---------------------------------------------------------------- 11-15 spreads
def spreads(e0, log0):
    idx = e0.index
    print("\n-- 11 monthly short put: same-expiry wing vs weekly wings (5% below the short strike)")
    em, lm = run("monthly 0.20 put (dte 30)", dte=30)
    allT = pd.Series(True, idx)
    ew, lw = run("monthly + same-expiry wing 5% below", dte=30, wing=(0.05, allT))
    tr, cost = [], 0.0
    for p in puts_of(lm):
        d = p["f"]
        while d < p["end"]:
            w = leg(d, "P", p["k"] * 0.95 / BT.t["QQQ"].close[d], 7, by="m")
            if w is None:
                d = sess_after(d); continue
            d1 = min(sess_after(w.expiration, 0), p["end"])
            tr.append(dict(right="P", k=w.strike, exp=w.expiration, q=p["n"], d0=d, d1=d1)); cost += mid(w) * 100 * p["n"]
            d = max(d1, sess_after(d))
    ov = book(tr, idx)
    yrs = len(idx) / 252
    show("monthly + weekly wings 5% below", eq_plus(em, ov), lm, f"wing debit {cost / CAP / yrs * 100:.2f}%/yr of start, net {ov.iloc[-1] / CAP / yrs * 100:+.2f}%/yr")
    print(f"    same-expiry wing net effect {(ew.iloc[-1] - em.iloc[-1]) / CAP / yrs * 100:+.2f}%/yr of start (path)")
    print("\n-- 12 buy a 7d 0.50 call, sell a 30d 0.20 put the same day (monthly cycles), per $ of put strike, mid fills")
    S = BT.t["QQQ"].close; rows = []
    for d in idx[:-25:21]:
        c, p = leg(d, "C", 0.50, 7), leg(d, "P", 0.20, 30)
        if c is None or p is None:
            continue
        dc, dp = sess_after(c.expiration, 0), sess_after(p.expiration, 0)
        cp = val("QQQ", dc, "C", c.strike, c.expiration) - mid(c)
        pp = mid(p) - val("QQQ", dp, "P", p.strike, p.expiration)
        tail = val("QQQ", dc, "P", p.strike, p.expiration) - val("QQQ", dp, "P", p.strike, p.expiration)   # put P&L after the call dies
        rows.append((cp / p.strike, pp / p.strike, tail / p.strike))
    r = np.array(rows)
    for j, nm in enumerate(("call alone", "put alone", "put after call expiry")):
        print(f"    {nm:24s} mean {r[:, j].mean() * 100:+.3f}% t {tstat(r[:, j]):.2f} worst {r[:, j].min() * 100:+.2f}%")
    cb = r[:, 0] + r[:, 1]
    print(f"    {'call + put':24s} mean {cb.mean() * 100:+.3f}% t {tstat(cb):.2f} worst {cb.min() * 100:+.2f}%  n {len(r)}")
    print("\n-- 13 + 29 breakout call-spread sleeve (new 126-session closing high, ~55-60d 0.50/0.25 call spread, debit b% of equity)")
    sleeve(e0, log0)
    print("\n-- 14 hedge budget: weekly 3%/8% OTM put spread vs 45-60d 10% OTM put vs 50/50, budget per year of equity")
    for bud in (0.01, 0.02):
        for wk in (1.0, 0.5, 0.0):
            tr = []
            for j, d in enumerate(idx[:-10]):
                E = e0[d]
                if wk and j % 5 == 0:
                    a, b = leg(d, "P", 0.97, 7, by="m"), leg(d, "P", 0.92, 7, by="m")
                    if a is not None and b is not None and mid(a) > mid(b):
                        q = wk * bud / 52 * E / ((mid(a) - mid(b)) * 100)
                        d1 = sess_after(a.expiration, 0)
                        tr += [dict(right="P", k=a.strike, exp=a.expiration, q=q, d0=d, d1=d1), dict(right="P", k=b.strike, exp=b.expiration, q=-q, d0=d, d1=d1)]
                if wk < 1 and j % 21 == 0:
                    c = leg(d, "P", 0.90, 55, by="m")
                    if c is not None and mid(c) > 0.02:
                        tr.append(dict(right="P", k=c.strike, exp=c.expiration, q=(1 - wk) * bud / 12 * E / (mid(c) * 100), d0=d, d1=sess_after(c.expiration, 0)))
            ov = book(tr, idx)
            show(f"budget {bud * 100:.0f}%/yr, weekly share {wk:.1f}", eq_plus(e0, ov), None, f"net {ov.iloc[-1] / CAP / yrs * 100:+.2f}%/yr")
    print("\n-- 15 calls at 30-45 DTE on the call signal, closed with ~21 days left (vs weekly calls)")
    for dte_c in (30, 45):
        e, l = run(f"{dte_c}d 0.50 call, close at 21d", cdte=dte_c, cclose=21)
        held = e.attrs["days_in_shares"]
        print(f"    calls sold {sum(1 for z in l if z[1] == 'sold C')}, closed at 21d {sum(1 for z in l if z[1] == 'closed 21d')}, days in shares {held} (base {e0.attrs['days_in_shares']})")
    for dl in (0.30, 0.40):
        e, l = run(f"45d {dl:.2f} call, close at 21d", cdte=45, cclose=21, cdelta=dl)


def sleeve(e0, log0, ret=False):
    idx = e0.index; S = BT.t["QQQ"].close
    hi = S.rolling(126).max()
    sma = S.rolling(50).mean()
    put_open = {}
    for p in puts_of(log0):
        for d in idx[(idx >= p["f"]) & (idx < p["end"])]:
            put_open[d] = p
    res = {}
    for mode in ("hold", "close-at-upper", "uncap", "choose"):
        for b in (0.01, 0.02):
            tr, until, ev, chose = [], idx[0], 0, [0, 0]
            for d in idx[126:-15]:
                if d < until or S[d] < hi[d]:
                    continue
                lo, up = leg(d, "C", 0.50, 58), leg(d, "C", 0.25, 58)
                if lo is None or up is None or lo.expiration != up.expiration or mid(lo) <= mid(up):
                    continue
                if mode == "choose" and d in put_open:                       # 26: keep the one losing less in a -10% gap per delta
                    p = put_open[d]; qp = quote("QQQ", d, "P", p["k"], p["exp"])
                    if qp is not None:
                        put_loss = (max(p["k"] - 0.9 * S[d], 0) - mid(qp)) / max(abs(qp.delta), 1e-3)
                        cs_loss = (mid(lo) - mid(up)) / max(lo.delta - up.delta, 1e-3)
                        chose[int(cs_loss < put_loss)] += 1
                        if put_loss <= cs_loss:
                            continue
                q = b * e0[d] / ((mid(lo) - mid(up)) * 100)
                end = idx[min(np.searchsorted(idx, sess_after(lo.expiration, 0)) - 7, len(idx) - 1)]   # close with ~7 sessions left
                d0 = sess_after(d); hit = None
                if mode in ("close-at-upper", "uncap"):
                    hit = next((x for x in idx[(idx > d0) & (idx < end)] if S[x] > up.strike), None)
                if mode == "close-at-upper" and hit is not None:
                    end = hit
                trl = dict(right="C", k=lo.strike, exp=lo.expiration, q=q, d0=d0, d1=end)
                trs = dict(right="C", k=up.strike, exp=up.expiration, q=-q, d0=d0, d1=end)
                if mode == "uncap" and hit is not None and S[hit] >= sma[hit]:   # bullish signal persists: buy back the short call
                    trs["d1"] = hit
                tr += [trl, trs]; until = end; ev += 1
            ov = book(tr, idx)
            res[(mode, b)] = ov
            extra = f"trades {ev}" + (f", spread chosen {chose[1]} put kept {chose[0]}" if mode == "choose" else "")
            show(f"wheel + sleeve {mode} {b * 100:.0f}%", eq_plus(e0, ov), None, extra)
    for lev in (1.1, 1.2):
        run(f"plain wheel lev {lev} (DD match)", lev=lev)
    return res


# ---------------------------------------------------------------- 16-20 protection and events
def protection(e0, log0):
    idx = e0.index; S = BT.t["QQQ"].close; T = BT.t["TLT"].close; yrs = len(idx) / 252
    print("\n-- 17 TLT call spread vs QQQ put spread (same debit, 30d 0.50/0.25) when QQQ 10d <= -5%")
    rows = []
    until = idx[0]
    for d in idx[10:-25]:
        if d < until or S[d] / S[sess_after(d, -10)] - 1 > -0.05:
            continue
        cond = "yields falling (TLT 10d > 0)" if T[d] / T[sess_after(d, -10)] - 1 > 0 else "yields rising"
        tl, ts = leg(d, "C", 0.50, 30, "TLT"), leg(d, "C", 0.25, 30, "TLT")
        ql, qs = leg(d, "P", 0.50, 30), leg(d, "P", 0.25, 30)
        if any(x is None for x in (tl, ts, ql, qs)) or tl.expiration != ts.expiration or ql.expiration != qs.expiration:
            continue
        r = {}
        for nm, (a, b, tk, rt) in {"TLT": (tl, ts, "TLT", "C"), "QQQ": (ql, qs, "QQQ", "P")}.items():
            deb = mid(a) - mid(b)
            d10, dx = sess_after(d, 10), sess_after(a.expiration, 0)
            v = lambda x: val(tk, x, rt, a.strike, a.expiration) - val(tk, x, rt, b.strike, b.expiration)
            r[nm] = (v(d10) / deb - 1, v(dx) / deb - 1)
        rows.append((d, cond, *r["TLT"], *r["QQQ"]))
        until = sess_after(d, 10)
    df = pd.DataFrame(rows, columns=["d", "cond", "tlt10", "tltx", "qqq10", "qqqx"])
    for c, g in df.groupby("cond"):
        print(f"    {c:30s} n {len(g):2d}  per $ debit: TLT +10s {g.tlt10.mean():+.2f} expiry {g.tltx.mean():+.2f} | QQQ +10s {g.qqq10.mean():+.2f} expiry {g.qqqx.mean():+.2f}")
    print("\n-- 18 hedge funded by 10%/20% of positive monthly wheel P&L vs the same total spent as a fixed monthly budget (30d 3% OTM put)")
    mon = e0.resample("ME").last(); pnl = mon.diff().fillna(mon.iloc[0] - CAP)
    for k in (0.10, 0.20):
        res = pnl.clip(lower=0) * k
        spend_pf = res.shift(1).fillna(0)                      # last month's profit funds this month's hedge
        spend_fx = pd.Series(spend_pf.sum() / len(spend_pf), spend_pf.index)
        for nm, sp in (("profit-funded", spend_pf), ("fixed monthly", spend_fx)):
            tr = []
            for m, amt in sp.items():
                ds = idx[(idx.year == m.year) & (idx.month == m.month)]
                if not len(ds) or amt <= 0:
                    continue
                h = leg(ds[0], "P", 0.97, 30, by="m")
                if h is not None and mid(h) > 0:
                    tr.append(dict(right="P", k=h.strike, exp=h.expiration, q=amt / (mid(h) * 100), d0=ds[0], d1=sess_after(h.expiration, 0)))
            ov = book(tr, idx)
            show(f"{nm} {k * 100:.0f}%", eq_plus(e0, ov), None, f"spent {sp.sum() / CAP / yrs * 100:.2f}%/yr, net {ov.iloc[-1] / CAP / yrs * 100:+.2f}%/yr")
    print("\n-- 19 put between two releases (CPI -> next FOMC or FOMC -> next CPI): sell the day after the first, expiry before the second")
    ev = sorted([(d, "CPI") for d in CPI] + [(d, "FOMC") for d in FOMC])
    rows = []
    for (a, ka), (b, kb) in zip(ev, ev[1:]):
        if ka == kb or a < idx[0] or b > idx[-1] or nsess(a, b) < 3:
            continue
        a = BT.sessions[np.searchsorted(BT.sessions, a)]                    # holiday: next session
        s = BT.t["QQQ"].surface(a, "P", BT.rate[a])
        if s is None:
            continue
        before = s[(s.expiration < b) & (s.expiration > a)]
        after = s[(s.expiration >= b) & (s.dte <= 10)]
        for nm, g in (("expires before 2nd", before), ("weekly through 2nd", after)):
            if g.empty:
                continue
            g = g[g.expiration == g.expiration.min()]
            p = g.loc[(g.delta.abs() - 0.20).abs().idxmin()]
            pl = (mid(p) - val("QQQ", sess_after(p.expiration, 0), "P", p.strike, p.expiration)) / p.strike
            rows.append((a, f"{ka}->{kb}", nm, pl, p.dte))
    df = pd.DataFrame(rows, columns=["d", "pair", "how", "pl", "dte"])
    for (pair, how), g in df.groupby(["pair", "how"]):
        print(f"    {pair:10s} {how:20s} n {len(g):2d} dte {g.dte.mean():4.1f} mean {g.pl.mean() * 100:+.3f}% of strike t {tstat(g.pl):.2f} "
              f"per day {g.pl.mean() / g.dte.mean() * 100:+.4f}% worst {g.pl.min() * 100:+.2f}%")
    print("\n-- 20 vega by expiry: the wheel holds one short expiry at a time")
    vg = []
    for p in puts_of(log0):
        q = quote("QQQ", p["f"], "P", p["k"], p["exp"])
        if q is not None:
            d1 = (np.log(q.spot / p["k"]) + 0.5 * q.iv ** 2 * q["T"]) / (q.iv * q["T"] ** .5)
            vg.append(q.spot * np.exp(-d1 * d1 / 2) / (2 * np.pi) ** .5 * q["T"] ** .5 * 100 * p["n"] * 0.05 / e0[p["f"]])
    print(f"    front-week short put: loss for +5 vol pts at sale mean {np.mean(vg) * 100:.2f}% of equity, max {np.max(vg) * 100:.2f}%; "
          f"no later-expiry bucket unless an overlay (hedge, calendar) adds one")


# ---------------------------------------------------------------- 21-30 execution and portfolio
def execution(e0, log0):
    print("\n-- 24 covered calls before QQQ ex-dividend: short call ITM with extrinsic < dividend the session before")
    dv = data.dividends("QQQ"); dv = dv[pd.to_datetime(dv.ex_dividend_date) >= e0.index[0]]
    calls = [l for l in log0 if l[1] == "sold C"]
    risk = []
    for _, r in dv.iterrows():
        x = pd.Timestamp(r.ex_dividend_date); d = sess_after(x, -1)
        for l in calls:
            if l[0] <= d and l[4] >= x:
                q = quote("QQQ", d, "C", l[2], l[4])
                S = BT.t["QQQ"].close[d]
                if S > l[2]:
                    ext = (mid(q) if q is not None else S - l[2]) - (S - l[2])
                    risk.append((d, ext, r.cash_amount, ext < r.cash_amount, l[5]))
    print(f"    ex-div dates {len(dv)}, open ITM short calls the day before {len(risk)}, extrinsic < dividend {sum(z[3] for z in risk)}; "
          f"cost if assigned early = dividend x shares: {sum(z[2] * 100 * z[4] for z in risk if z[3]) / CAP * 100:.3f}% of start in total")
    print("\n-- 27 / 28 sizing at $100k (lots matter): base, cut one lot after 60-session option P&L < -x% of equity, quarterly frozen ceiling")
    for cap in (1e5, 1e6):
        run(f"base cap {cap:,.0f}", cap=cap)
        for x in (0.01, 0.02, 0.03):
            e, l = run(f"  one lot less after option P&L < -{x * 100:.0f}%", cap=cap, optloss=x)
            print(f"      cut on {ST.get('cut', 0)} put sales")
        run("  quarterly frozen lot ceiling", cap=cap, qceil=1)
    print("\n-- 30 replacement put misses after a +roll buy-back: retry next session vs skip to the closed put's expiry (base = fills)")
    S = BT.t["QQQ"].close
    for how in ("retry", "skip"):
        e, l = run(f"missed replacement: {how}", miss=how)
        md = ST.get("missed", [])
        if md:
            mv = [S[sess_after(d, 2)] / S[sess_after(d)] - 1 for d in md]
            print(f"    misses {len(md)}, QQQ move over the missed session mean {np.mean(mv) * 100:+.2f}% (t {tstat(mv):.2f})")


def main():
    global BT, PICK, BLK
    what = {int(x) for x in sys.argv[1:]} or set(range(1, 31))
    BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ", "TLT")), "2020-03-02")
    PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(BT.sessions))
    WH.__dict__.update(choose10=choose10, early=early, size=size, offc=offc, TAG=TAG)
    print(f"{'run':44s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s}")
    e0, log0 = run("base")
    if what & {1, 2, 3, 4, 5, 6}:
        strikes(e0, log0)
    if what & {7, 8, 9, 10}:
        rolls(e0, log0)
    if what & {11, 12, 13, 14, 15, 26, 29}:
        spreads(e0, log0)
    if what & {16, 17, 18, 19, 20}:
        protection(e0, log0)
    if what & {21, 22, 23, 24, 25, 27, 28, 30}:
        execution(e0, log0)


if __name__ == "__main__":
    main()

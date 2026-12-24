"""Five user ideas on the final QQQ wheel (2020-03 to 2026-12, baseline as in wheel_roll_straddle_limit.final_wheel):
  el      put strike = max (mid - expected expiry payoff) / strike among 0.10-0.30 (or 0.15-0.25) delta in the wheel's
          expiry; expected payoff from QQQ's own prior h-session returns (2016-12+, h = sessions to expiry), raw or
          scaled by today's 20d vol / the vol at each past start.
  prot    open short put closes at >= TH delta: next session buy the same-expiry put ~W below its strike (spread, held to
          expiry) or buy the short back outright (the wheel then sells a new put as usual); fills at mid (fill 0.5).
  cspr    each 0.50-delta call sale also buys the same-expiry ~D-delta call (call spread over the shares), at mid.
  civ     calls only when the 0.50-delta 7d call IV > its trailing N-session median (prior days only).
  evcal   QQQ FOMC/CPI: at the prior close sell the ~7d ATM straddle, buy the ~21d one; close both at the event close.
          vs the outright short near straddle; bid/ask fills and mid. "rich" = 7d/21d IV above the median of prior events.
Longs are marked at intrinsic until expiry (understates the call spread's interim value, exact at expiry).
  deck-stack exec backend -- python -m engine.experiments.wheel_ideas_batch3 [el prot cspr civ evcal]"""
import os
import dataclasses
import inspect
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

PROT, CSPR, EL = None, None, None            # (th, mode, w) / long call delta / (lo, hi, scaled)
SRC = inspect.getsource(WH.wheel)
REP = [
    ('cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None', 'cash += lpay(long, S[d]) * 100 * long["n"]; long = None'),
    ("        if (roll.get(d, False)", "        if PROT and short and short[\"right\"] == \"P\" and long is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:\n"
     "            cash, short, long = protect(t, bt, d, sess[i + 1], short, cash, log)\n        if (roll.get(d, False)"),
    ('log.append((f, "sold " + right, row.strike, row.bid, row.expiration)); att["n"][f] = n\n',
     'log.append((f, "sold " + right, row.strike, row.bid, row.expiration)); att["n"][f] = n\n'
     '                        if right == "C" and CSPR:\n                            long = buy_call(t, bt, f, short, cash) or long\n'
     '                            cash -= long["cost"] if long and long.get("new") else 0\n'
     '                            if long: long["new"] = False\n'),
    ('(max(long["strike"] - S[d], 0) * 100 * long["n"] if long else 0)', '(lpay(long, S[d]) * 100 * long["n"] if long else 0)'),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)


def lpay(o, s):
    return max(s - o["strike"], 0) if o.get("right") == "C" else max(o["strike"] - s, 0)


def mid(r):
    return (r.bid + r.ask) / 2


def protect(t, bt, d, f, short, cash, log):
    q = WH.quote(t, bt, d, short)
    if q is None or abs(q.delta) < PROT[0]:
        return cash, short, None
    if PROT[1] == "close":
        qf = WH.fquote(t, bt, f, short)
        if qf is None:
            return cash, short, None
        log.append((d, "pclosed"))
        return cash - mid(qf) * 100 * short["n"], None, None
    s = t.surface(f, "P", bt.rate[f])
    s = s[s.expiration == short["expiration"]] if s is not None else []
    if not len(s):
        return cash, short, None
    w = s.iloc[(s.strike - (1 - PROT[2]) * short["strike"]).abs().argmin()]
    log.append((d, "protected"))
    return cash - mid(w) * 100 * short["n"], short, dict(strike=w.strike, n=short["n"], exp_s=short["exp_s"], right="P")


def buy_call(t, bt, f, short, cash):
    s = t.surface(f, "C", bt.rate[f])
    s = s[(s.expiration == short["expiration"]) & (s.strike > short["strike"])] if s is not None else []
    if not len(s):
        return None
    w = s.iloc[(s.delta - CSPR).abs().argmin()]
    return dict(strike=w.strike, n=short["n"], exp_s=short["exp_s"], right="C", cost=mid(w) * 100 * short["n"], new=True)


for k in ("lpay", "protect", "buy_call"):
    setattr(WH, k, globals()[k])
WH.PROT = WH.CSPR = None
exec(SRC, WH.__dict__)

BASE_PICK = tied(lambda a, b: a if spread(a) <= spread(b) else b)
QB = pd.read_parquet(sorted(Path("engine/.cache/bars").glob("QQQ_*.parquet"))[0]).adj_close   # 2016-12+
QB.index = pd.DatetimeIndex(QB.index).normalize()
RV = QB.pct_change().rolling(20).std()


def el_pick(surf, target, dte, rng, costs, *a, **k):
    row = BASE_PICK(surf, target, dte, rng, costs, *a, **k)
    if EL is None or row is None or surf.right.iloc[0] != "P":
        return row
    day = row.expiration - pd.Timedelta(days=int(row.dte))
    h = max(int(np.busday_count(day.date(), row.expiration.date())), 1)
    c = QB[QB.index <= day]
    r = (c.shift(-h) / c - 1).dropna()
    if EL[2]:
        r = r * (RV[c.index[-1]] / RV.reindex(r.index)).replace([np.inf], np.nan)
        r = r.dropna()
    g = surf[(surf.expiration == row.expiration) & surf.delta.abs().between(EL[0], EL[1])]
    g = g[(g.ask - g.bid) <= costs.max_spread_pct * mid(g) + 0.05]
    if g.empty:
        return row
    S = g.spot.iloc[0]
    st = S * (1 + r.to_numpy())
    loss = np.array([np.maximum(K - st, 0).mean() for K in g.strike])
    return g.iloc[int(np.argmax((mid(g).to_numpy() - loss) / g.strike.to_numpy()))]


WH.pick = el_pick


def run(bt, **kw):
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    calls = kw.pop("calls", WH.rules(bt, "QQQ")["down+intra"])
    e, log = WH.wheel(bt, "QQQ", calls, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5, **kw)
    return e, log


def show(name, e, log, base=None):
    s = WH.stats(e)
    n = {k: sum(1 for l in log if l[1] == k) for k in ("sold P", "assigned", "protected", "pclosed")}
    ed = f" dCAGR {(s['cagr'] - base['cagr']) * 100:+6.2f}" if base else ""
    print(f"{name:40s} CAGR {s['cagr'] * 100:6.2f} Sharpe {s['sharpe']:5.2f} DD {s['max_dd'] * 100:6.2f} "
          f"20-22 {s['cagr 2020-22'] * 100:6.2f} 23+ {s['cagr 2023+'] * 100:6.2f}{ed} puts {n['sold P']} assigned "
          f"{n['assigned']} ({n['assigned'] / max(n['sold P'], 1) * 100:.1f}%) prot {n['protected']} closed {n['pclosed']}", flush=True)
    return s


def set_(**kw):
    global PROT, CSPR, EL
    PROT, CSPR, EL = kw.get("PROT"), kw.get("CSPR"), kw.get("EL")
    WH.PROT, WH.CSPR = PROT, CSPR


def evcal(bt):
    src = Path("engine/experiments/event_straddles.py").read_text()
    ns = {"pd": pd}
    exec(src[src.index("FOMC ="):src.index("ALL_EV")], ns)
    t, sess, out = bt.t["QQQ"], pd.DatetimeIndex(bt.sessions), []
    evset = set(ns["EVENTS"]["FOMC"]) | set(ns["EVENTS"]["CPI"])
    ctrl = [d for d in sess[1:] if d not in evset and d >= pd.Timestamp("2020-03-03")] if "ctrl" in sys.argv else []
    for kind, evs in list(ns["EVENTS"].items()) + [("CTRL", ctrl)]:
        for ev in evs:
            i = sess.searchsorted(ev)
            if i == 0 or i >= len(sess) or sess[i] != ev:
                continue
            d0, d1 = sess[i - 1], sess[i]
            legs = {}
            for right in "CP":
                s0, s1 = t.surface(d0, right, bt.rate[d0]), t.surface(d1, right, bt.rate[d1])
                if s0 is None or s1 is None:
                    break
                S = s0.spot.iloc[0]
                xs = pd.DatetimeIndex(np.sort(s0.expiration.unique()))
                near = [x for x in xs if x > ev and (x - d0).days <= 12]
                far = xs[np.argmin(np.abs((xs - d0).days - 21))] if len(xs) else None
                if not near or far is None or (far - near[0]).days < 7:
                    break
                for leg, x in (("n", near[0]), ("f", far)):
                    g = s0[s0.expiration == x]
                    k = legs.get("k" + leg, g.strike.iloc[(g.strike - S).abs().argmin()])
                    legs["k" + leg] = k
                    a, b = g[g.strike == k], s1[(s1.expiration == x) & (s1.strike == k)]
                    if not len(a) or not len(b):
                        break
                    legs[leg + right] = (a.iloc[0], b.iloc[0])
            if len(legs) != 6:
                continue
            n0 = lambda f: sum(f(legs["n" + r][0]) for r in "CP")
            n1 = lambda f: sum(f(legs["n" + r][1]) for r in "CP")
            f0 = lambda f: sum(f(legs["f" + r][0]) for r in "CP")
            f1 = lambda f: sum(f(legs["f" + r][1]) for r in "CP")
            S = legs["nC"][0].spot
            ivn = np.mean([legs["n" + r][0].iv for r in "CP"]); ivf = np.mean([legs["f" + r][0].iv for r in "CP"])
            bid, ask = (lambda r: r.bid), (lambda r: r.ask)
            out.append(dict(ev=ev, kind=kind, ratio=ivn / ivf, ivn=ivn, im=n0(mid) / S, ret=legs["nC"][1].spot / S - 1,
                            short_x=(n0(bid) - n1(ask)) / S, short_m=(n0(mid) - n1(mid)) / S,
                            cal_x=(n0(bid) - n1(ask) + f1(bid) - f0(ask)) / S, cal_m=(n0(mid) - n1(mid) + f1(mid) - f0(mid)) / S))
            if kind != "CPI":
                continue
            row, x = out[-1], near[0]
            w0, w1 = (s[(s.expiration == x)] for s in (t.surface(d0, "C", bt.rate[d0]), t.surface(d0, "P", bt.rate[d0])))
            e0, e1 = (s[(s.expiration == x)] for s in (t.surface(d1, "C", bt.rate[d1]), t.surface(d1, "P", bt.rate[d1])))
            q = None
            try:
                q = data.chain_5m("QQQ", d1, x)
                q = q[(q.bid > 0) & (q.ask >= q.bid)]
                q = q.assign(t=pd.to_datetime(q.timestamp).dt.strftime("%H:%M"))
            except Exception as ex:
                print("chain_5m", d1.date(), ex, flush=True)
            def at(tm, right, k, side):                          # 5-min quote at time tm (None if missing)
                if q is None:
                    return np.nan
                v = q[(q.t == tm) & (q.right == right) & (q.strike == k)][side]
                return v.iloc[0] if len(v) else np.nan
            kn = legs["kn"]
            for tm in ("09:35", "10:00", "12:00"):           # buy the straddle back after the release instead of the close
                row[f"short_{tm[:2]}{tm[3:]}"] = (n0(bid) - at(tm, "C", kn, "ask") - at(tm, "P", kn, "ask")) / S
            for w in (0.02, 0.03, 0.05):                     # iron fly: buy OTM wings at the same expiry
                kc = w0.strike.iloc[(w0.strike - S * (1 + w)).abs().argmin()]
                kp = w1.strike.iloc[(w1.strike - S * (1 - w)).abs().argmin()]
                c0, p0 = w0[w0.strike == kc].iloc[0], w1[w1.strike == kp].iloc[0]
                c1, p1 = e0[e0.strike == kc], e1[e1.strike == kp]
                if not len(c1) or not len(p1):
                    continue
                cost0 = c0.ask + p0.ask
                row[f"fly{int(w * 100)}_x"] = row["short_x"] + (c1.bid.iloc[0] + p1.bid.iloc[0] - cost0) / S
                row[f"fly{int(w * 100)}_0935"] = row["short_0935"] + (at("09:35", "C", kc, "bid") + at("09:35", "P", kp, "bid") - cost0) / S
                row[f"fly{int(w * 100)}_risk"] = (max(kc - kn, kn - kp) - (n0(bid) - cost0)) / S   # max loss per $ notional
    r = pd.DataFrame(out).sort_values("ev").reset_index(drop=True)
    r["rich"] = r.ratio > r.ratio.expanding().median().shift(1)
    _tmp = str("engine/reports/wheel_event_cal.csv") + ".tmp"
    r.to_csv(_tmp, index=False)
    os.replace(_tmp, "engine/reports/wheel_event_cal.csv")
    print(f"\nEvent calendar, QQQ, n {len(r)} ({r.ev.min().date()}..{r.ev.max().date()}), P&L % of spot per straddle pair")
    for name, g in (("all", r), ("rich (7d/21d > prior median)", r[r.rich]), ("not rich", r[~r.rich & r.ratio.expanding().median().shift(1).notna()]),
                    ("rich FOMC", r[r.rich & (r.kind == "FOMC")]), ("rich CPI", r[r.rich & (r.kind == "CPI")]), ("rich CPI <=2022", r[r.rich & (r.kind == "CPI") & (r.ev.dt.year <= 2022)]), ("rich CPI 2023+", r[r.rich & (r.kind == "CPI") & (r.ev.dt.year >= 2023)]),
                    ("rich <=2022", r[r.rich & (r.ev.dt.year <= 2022)]), ("rich 2023+", r[r.rich & (r.ev.dt.year >= 2023)])):
        cells = " ".join(f"{c} {g[c].mean() * 100:+.3f} (t {g[c].mean() / g[c].std(ddof=1) * len(g) ** .5:+.2f})" for c in ("cal_x", "cal_m", "short_x", "short_m"))
        print(f"  {name:30s} n {len(g):3d} {cells}")
    return r


def overlay(bt, e, base, r):
    """Rich-CPI sleeve on the wheel: at each signal event, k x wheel equity (at the prior close) in straddle notional
    (k x E / (100 S) pairs), return k x P&L / spot booked at the event close and compounded into the wheel. Margin not modelled."""
    cpi = r[r.kind == "CPI"].copy()
    cpi["rich_cpi"] = cpi.ratio > cpi.ratio.expanding().median().shift(1)        # prior CPI events only
    for sig in ("rich", "all"):
        g = cpi if sig == "all" else cpi[cpi[sig]]
        for col in ("short_x", "short_0935", "short_1000", "short_1200", "fly2_x", "fly3_x", "fly5_x", "fly2_0935", "fly3_0935", "fly5_0935"):
            eras = " ".join(f"{n} n {len(h)} {h[col].mean() * 100:+.3f}% t {h[col].mean() / h[col].std(ddof=1) * len(h) ** .5:+.2f} hit {(h[col] > 0).mean() * 100:.0f}%"
                            for n, h in (("<=2022", g[g.ev.dt.year <= 2022]), ("2023+", g[g.ev.dt.year >= 2023]), ("2024+", g[g.ev.dt.year >= 2024])))
            print(f"  CPI {sig:8s} {col}: n {len(g)} worst {g[col].min() * 100:+.2f}% best {g[col].max() * 100:+.2f}% | {eras}", flush=True)
            for k in (1.0, 2.0, 4.0):
                f = pd.Series(1.0, e.index)                      # sleeve return on wheel equity, compounded
                for _, x in g.iterrows():
                    f[x.ev] *= 1 + k * np.nan_to_num(x[col])
                show(f"  +CPI {sig} {col} x{k}", e * f.cumprod(), [], base)


def cpi_page(bt, e0):
    """Chart JSONs for the QQQ wheel page's two CPI tabs (render: chart_html.py, pack into qqq_wheel.html), plus the
    sleeve alone (cash between events, no T-bill interest) so its own CAGR shows."""
    r = pd.read_csv("engine/reports/wheel_event_cal.csv", parse_dates=["ev"])
    g = r[(r.kind == "CPI") & r.rich].set_index("ev")
    q = bt.t["QQQ"].close.reindex(e0.index)
    st = lambda e: {**WH.stats(e), "cagr 2020-22": WH.stats(e[:"2022"])["cagr"], "cagr 2023+": WH.stats(e["2022-12-30":])["cagr"]}   # 2023+ from the 2022 year-end close (stats CAGR base)
    for tag, col, k, name, how, worst in (
            ("cpi", "short_x", 1, "naked short straddle x1", "sell 1 ATM call + 1 ATM put (nearest weekly expiry after the release)",
             "Unlimited: QQQ moves against you 1:1 past the priced move (~1.9%). A 5% CPI gap ~ -3.1% of equity, 10% ~ -8%."),
            ("cpifly", "fly3_x", 2, "iron fly 3% wings x2", "sell 1 ATM call + 1 ATM put and buy a call ~3% above and a put ~3% below spot, same weekly expiry",
             "Capped: wing width minus credit, mean 1.5%, max 2.2% of notional, so at x2 at most ~4.4% of equity per event.")):
        x = g[col].fillna(0)                                            # missing wing quote = no trade
        f = pd.Series(1.0, e0.index)
        for d, v in x.items():
            f[d] *= 1 + k * v
        ov, alone = e0 * f.cumprod(), f.cumprod() * e0.iloc[0]
        pnl = k * ov.shift(1).reindex(x.index).values * x.values
        tr = [[str(d.date()), "CPI", float(q[q.index[q.index.get_loc(d) - 1]]), None, str(d.date()), float(ov[d]),
               f"CPI {d.date()}: sold at the prior close, bought back at today's close. QQQ {row.ret * 100:+.2f}% vs priced {row.im * 100:.2f}%. "
               f"{k * row[col] * 100:+.2f}% of equity, ${p:+,.0f}." if row[col] == row[col] else f"CPI {d.date()}: wing quote missing, skipped."]
              for (d, row), p in zip(g.iterrows(), pnl)]
        yr = "".join(f"<tr><td>{y}</td><td>{len(h)}</td><td>{h.mean() * 100:+.2f}%</td><td>{(h > 0).mean() * 100:.0f}%</td></tr>"
                     for y, h in g[col].dropna().groupby(g[col].dropna().index.year))
        desc = f"""<p><b>Idea.</b> A one-night sleeve next to the live QQQ wheel (no wheel rule changes). On CPI day the QQQ weekly straddle
prices a ~1.9% move; QQQ moved 0.9% on average (2020-03..2025-10), and 46 of 53 times it stayed inside. The same trade on 1,425 ordinary nights
made nothing (+0.012%, t 0.77): the overpricing is CPI-specific. Hot or cool CPI does not matter, only the size of the move.</p>
<p><b>Rule.</b> The session before a CPI release, 15:30-15:45 New York: if the ATM 7-day IV / ATM ~21-day IV is above its median over all
earlier CPI and FOMC events ("rich", about 3 nights a year), {how}. Buy it all back at the CPI-day close (09:35 buyback loses, noon is close
to the close). Fills at bid to open, ask to close.</p>
<p><b>Sizing.</b> Notional = {k}x account equity: contracts = {k} x equity / (100 x QQQ price). $100k at QQQ $600: {k * 100000 / 60000:.1f} straddles.</p>
<p><b>Worst case.</b> {worst} Margin next to the wheel's cash-secured puts is not modelled.</p>
<p><b>Sleeve alone (no wheel, cash between events).</b> CAGR {WH.stats(alone)['cagr'] * 100:.2f}%, Sharpe {WH.stats(alone)['sharpe']:.2f},
max DD {WH.stats(alone)['max_dd'] * 100:.2f}%: it is in the market ~3 nights a year, so on its own it is small.</p>
<p><b>By year ({col}, % of notional per event).</b></p><table><tr><th>year</th><th>events</th><th>mean</th><th>hit</th></tr>{yr}</table>
<p>Source: <code>engine/experiments/wheel_ideas_batch3.py cpipage</code>, RESEARCH_LOG 2026-12-16 (CPI sleeve). n = 20 rich events:
candidate, not in live.</p>"""
        print(f"{name}: sleeve alone CAGR {WH.stats(alone)['cagr'] * 100:.2f} Sharpe {WH.stats(alone)['sharpe']:.2f} DD {WH.stats(alone)['max_dd'] * 100:.2f}; "
              f"with wheel {WH.stats(ov)['cagr'] * 100:.2f} / {WH.stats(ov)['sharpe']:.2f}")
        _dst = f"engine/reports/qqq_wheel_{tag}_chart.json"
        _tmp = str(_dst) + ".tmp"
        json.dump(dict(desc=desc, title=f"QQQ wheel + CPI {name} (rich nights, prior close to CPI-day close, bid/ask fills, 2020-03 to now)",
                       note=f"{len(g)} rich CPI nights. Marker = CPI day, at the prior close.",
                       stats={f"wheel + CPI {name}": st(ov), "wheel": st(e0), "CPI sleeve alone": st(alone)},
                       dates=[str(d.date()) for d in e0.index],
                       equity={f"wheel + CPI {name}": list(ov.values), "wheel": list(e0.values), "CPI sleeve alone": list(alone.values)},
                       names={"QQQ": dict(px=list(q.values), trades=tr, shade=[0] * len(q), panels=[])}),
                  open(_tmp, "w"), default=float)
        os.replace(_tmp, _dst)


def main():
    what = sys.argv[1:] or ["el", "prot", "cspr", "civ", "evcal"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    set_()
    e, log = run(bt)
    base = show("baseline (final wheel)", e, log)
    if "el" in what:
        for lo, hi, sc in ((0.10, 0.30, False), (0.10, 0.30, True), (0.15, 0.25, False), (0.15, 0.25, True)):
            set_(EL=(lo, hi, sc))
            show(f"el {lo}-{hi} {'vol-scaled' if sc else 'raw'}", *run(bt), base)
        set_()
    if "prot" in what:
        for th in (0.35, 0.45):
            for w in (0.02, 0.04):
                set_(PROT=(th, "spread", w))
                show(f"prot d>={th} spread {w:.0%} below", *run(bt), base)
            set_(PROT=(th, "close", 0))
            show(f"prot d>={th} buy back outright", *run(bt), base)
        blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
        for w in (0.02, 0.04):
            set_()
            show(f"always-on wing {w:.0%} below", *run(bt, wing=(w, pd.Series(True, blk.index))), base)
        set_()
    if "cspr" in what:
        for dl in (0.10, 0.15, 0.25):
            set_(CSPR=dl)
            show(f"call spread, long {dl} call", *run(bt), base)
        set_()
    if "civ" in what:
        t = bt.t["QQQ"]
        iv = {}
        for d in bt.sessions:
            r = BASE_PICK(t.surface(d, "C", bt.rate[d]), 0.5, 7, (0.4, 0.6), bt.cfg.costs) if d in t.close.index else None
            if r is not None:
                iv[d] = r.iv
        iv = pd.Series(iv)
        sig = WH.rules(bt, "QQQ")["down+intra"]
        fwd = t.close.shift(-5) / t.close - 1
        for n in (20, 60):
            rich = (iv > iv.rolling(n).median().shift(1)).reindex(sig.index, fill_value=False)
            blocked = sig & ~rich & sig.index.isin(iv.index)
            print(f"civ N{n}: signal days {int(sig[iv.index.min():].sum())}, blocked {int(blocked.sum())}; 5d QQQ fwd blocked "
                  f"{fwd[blocked].mean() * 100:+.2f}% vs kept {fwd[sig & rich].mean() * 100:+.2f}%")
            show(f"civ calls only if IV > {n}d median", *run(bt, calls=sig & rich), base)
    if "evcal" in what or "cpi" in what:
        r = evcal(bt)
        if "cpi" in what:
            overlay(bt, e, base, r)
    if "cpipage" in what:
        cpi_page(bt, e)


if __name__ == "__main__":
    main()

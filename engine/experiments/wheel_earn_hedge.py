"""Two mega-cap earnings option ideas (ThetaData EOD closing bid/ask, data.earnings dates, report session = first close
trading on the news, events.report_sessions; IS <= 2023, OOS 2024+).
 6 - pre-earnings straddle: buy the ATM straddle (nearest expiry on/after the report session) k = 5 (also 1/2/3)
     sessions before the last close before the announcement, sell it at that close (never held through the report).
     Return on premium: buy at the ask, sell at the bid; also mid to mid.
 7 - report hedge: at the last close before a mega-cap report buy (a) a reporter put spread ATM / -5% and (b) a QQQ put
     spread ATM / -2% (expiry nearest on/after the report session), each with a debit of 0.25% of a $208,627 wheel's
     notional, sold at the close of the report session (long at the bid, short bought back at the ask). Compared with the
     wheel-equivalent QQQ loss (notional x QQQ return over the same close-to-close).
  deck-stack exec backend -- sh -c 'cd /app && PYTHONPATH=/app python -u engine/experiments/wheel_earn_hedge.py'"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.events import report_sessions

NAMES = os.environ.get("NAMES", "AAPL,MSFT,NVDA,AMZN,META,GOOGL").split(",")
HEDGE = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
OOS, NOTIONAL, BUDGET = pd.Timestamp("2024-01-01"), 208_627, 0.0025 * 208_627
_ch = {}


def chain(tk, d):
    if (tk, d.year) not in _ch:
        cur = sorted((data.ROOT / "chain_eod" / tk).glob(f"{d.year}_*.parquet"))   # running year: reuse the newest copy, no refetch
        c = pd.read_parquet(cur[-1]) if cur and d.year == pd.Timestamp.now(tz="America/New_York").year else data.chain_eod(tk, d.year)
        _ch[tk, d.year] = {k: g for k, g in c[(c.ask > 0) & (c.ask >= c.bid)].groupby("date")}   # zero bids kept: an exit quote may be worthless
    return _ch[tk, d.year].get(d)


def contract(g, right, strike, exp):
    m = g[(g.right == right) & (g.strike == strike) & (g.expiration == exp)] if g is not None else []
    return m.iloc[0] if len(m) else None


def nearest(g, right, exp, k):
    g = g[(g.right == right) & (g.expiration == exp)]
    return g.iloc[(g.strike - k).abs().argmin()] if len(g) else None


def expiry(g, after):
    e = g.expiration[g.expiration >= after]
    return e.min() if len(e) else None


def events(tk):
    b, e = data.bars(tk, start="2019-06-01"), data.earnings(tk)
    idx = report_sessions(zip(e.report_date, e.when), [s.date() for s in b.index])
    return b, [i for i in idx if b.index[i] >= pd.Timestamp("2020-01-02") and i >= 6]


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    return dict(n=len(x), mean=x.mean() * 100, median=x.median() * 100, t=x.mean() / x.std() * len(x) ** .5 if len(x) > 2 else np.nan,
                hit=(x > 0).mean() * 100)


def table(title, groups):
    print(f"\n{title}\n| group | n | mean % | median % | t | hit % |\n|---|---|---|---|---|---|")
    for lab, x in groups:
        s = stats(x)
        print(f"| {lab} | {s['n']} | {s['mean']:.2f} | {s['median']:.2f} | {s['t']:.2f} | {s['hit']:.0f} |")


def idea6():
    rows = []
    for tk in NAMES:
        b, idx = events(tk)
        for i in idx:
            rep, d1 = b.index[i], b.index[i - 1]
            g1 = chain(tk, d1)
            for k in (1, 2, 3, 5):
                d0 = b.index[i - 1 - k]
                g0 = chain(tk, d0)
                if g0 is None or g1 is None:
                    continue
                ex = expiry(g0, rep)
                if ex is None:
                    continue
                c0 = nearest(g0, "C", ex, b.close[d0])
                if c0 is None or c0.bid <= 0:
                    continue
                p0 = contract(g0, "P", c0.strike, ex)
                c1, p1 = contract(g1, "C", c0.strike, ex), contract(g1, "P", c0.strike, ex)
                if p0 is None or c1 is None or p1 is None:
                    continue
                mid = lambda o: (o.bid + o.ask) / 2
                rows.append(dict(tk=tk, rep=rep, k=k, exe=(c1.bid + p1.bid) / (c0.ask + p0.ask) - 1,
                                 mid=(mid(c1) + mid(p1)) / (mid(c0) + mid(p0)) - 1))
    r = pd.DataFrame(rows)
    r5 = r[r.k == 5]
    print("# Idea 6: pre-earnings straddle, exit at the last close before the report (return on premium per trade)")
    table("k = 5 sessions, executable (buy ask, sell bid) / mid", [("exec all", r5.exe), ("mid all", r5.mid),
          ("exec IS <= 2023", r5.exe[r5.rep < OOS]), ("exec OOS 2024+", r5.exe[r5.rep >= OOS])]
          + [(f"exec {y}", r5.exe[r5.rep.dt.year == y]) for y in sorted(r5.rep.dt.year.unique())]
          + [(f"exec {tk}", r5.exe[r5.tk == tk]) for tk in NAMES])
    table("entry sensitivity (sessions before the last pre-report close)",
          [(f"k={k} {lab}", r[r.k == k][col]) for k in (1, 2, 3, 5) for lab, col in (("exec", "exe"), ("mid", "mid"))])


def idea7():
    b = {tk: events(tk) for tk in HEDGE}
    q = data.bars("QQQ", start="2019-06-01").close
    rows, miss = [], []
    for tk, (bb, idx) in b.items():
        for i in idx:
            d0, d1, rep = bb.index[i - 1], bb.index[i], bb.index[i]
            if d0 not in q.index or d1 not in q.index:
                continue
            leg = {}
            for u, S0, w in ((tk, bb.close[d0], 0.05), ("QQQ", q[d0], 0.02)):
                g0, g1 = chain(u, d0), chain(u, d1)
                ex = expiry(g0, rep + pd.Timedelta(days=1)) if g0 is not None and g1 is not None else None
                lo = nearest(g0, "P", ex, S0) if ex is not None else None
                sh = nearest(g0, "P", ex, S0 * (1 - w)) if lo is not None else None
                if sh is None or sh.strike >= lo.strike or sh.bid <= 0:
                    break
                lo1, sh1 = contract(g1, "P", lo.strike, ex), contract(g1, "P", sh.strike, ex)
                if lo1 is None or sh1 is None:
                    break
                debit = lo.ask - sh.bid
                if debit <= 0:
                    break
                leg[u] = BUDGET * ((lo1.bid - sh1.ask) / debit - 1)          # P&L of BUDGET dollars of debit
            miss.append(len(leg) < 2)
            if len(leg) == 2:
                rows.append(dict(tk=tk, rep=rep, own=leg[tk], qqq=leg["QQQ"], qret=q[d1] / q[d0] - 1,
                                 rret=bb.close[d1] / bb.close[d0] - 1))
    r = pd.DataFrame(rows)
    r["loss"] = -NOTIONAL * r.qret
    print(f"\n# Idea 7: report-day hedge, debit ${BUDGET:,.0f} (0.25% of ${NOTIONAL:,}) per event per hedge, n = {len(r)} (no quotes: {sum(miss)})")
    print("| set | n | QQQ loss $ (sum) | reporter spread P&L $ | offset % | QQQ spread P&L $ | offset % |\n|---|---|---|---|---|---|---|")
    for lab, m in (("all events", r.qret > -9), ("QQQ fell", r.qret < 0), ("QQQ fell, reporter fell", (r.qret < 0) & (r.rret < 0)),
                   ("QQQ fell, reporter up", (r.qret < 0) & (r.rret >= 0)), ("QQQ fell >1%", r.qret < -0.01),
                   ("IS <= 2023", r.rep < OOS), ("OOS 2024+", r.rep >= OOS)):
        x, L = r[m], r[m].loss.sum()
        print(f"| {lab} | {len(x)} | {L:,.0f} | {x.own.sum():,.0f} | {x.own.sum() / L * 100 if L > 0 else np.nan:.0f} | "
              f"{x.qqq.sum():,.0f} | {x.qqq.sum() / L * 100 if L > 0 else np.nan:.0f} |")
    print(f"mean cost per event (% of notional): reporter {r.own.mean() / NOTIONAL * 100:.3f}, QQQ {r.qqq.mean() / NOTIONAL * 100:.3f}; "
          f"return on debit: reporter {r.own.mean() / BUDGET * 100:.1f}% (t {r.own.mean() / r.own.std() * len(r) ** .5:.2f}), "
          f"QQQ {r.qqq.mean() / BUDGET * 100:.1f}% (t {r.qqq.mean() / r.qqq.std() * len(r) ** .5:.2f})")
    print(f"corr with QQQ loss: reporter {r.own.corr(r.loss):.2f}, QQQ {r.qqq.corr(r.loss):.2f}")


if __name__ == "__main__":
    idea6()
    idea7()

"""30 DTE SPY iron condor (video BlvQLYEz3JY, 'Backtest Everything', 5 years: short 10 delta, wide wings, enter only when
VIX is 15-25, take profit at 50%, no stop; claimed +$18,186, the best of ~100 configs; 16 delta +$16,561, 20 delta +$502,
low VIX 8-15 lost money). Our cached 15:50 SPY chains 2020-2026. One condor at a time: on a flat day open the expiry
nearest 30 DTE (25-35), shorts nearest the target delta, longs nearest the wing delta (OTM side's Black-76 IV, forward from
put-call parity); mark daily, buy back when the cost to close <= (1 - target) x credit, else settle at expiry on the SPY
close. VIX proxy = 30 DTE ATM IV of the same chain (no VIX cache). Fills halfway between mid and the far side, plus
$0.65/contract/leg. Return on risk = P&L / (widest wing - credit). Tails: halves, w/o best 5%, worst trades, by year.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/condor_30dte.py"""
import math
import numpy as np
import pandas as pd
from engine import data

H, FEE = 0.5, 0.0065
erf = np.vectorize(math.erf)
N = lambda x: 0.5 * (1 + erf(x / np.sqrt(2)))


def iv(price, F, K, T, call):
    lo, hi = np.full(len(K), 1e-3), np.full(len(K), 5.0)
    for _ in range(50):
        s = (lo + hi) / 2
        d1 = (np.log(F / K) + s * s * T / 2) / (s * np.sqrt(T))
        c = F * N(d1) - K * N(d1 - s * np.sqrt(T))
        v = np.where(call, c, c - F + K)
        hi, lo = np.where(v > price, s, hi), np.where(v > price, lo, s)
    return (lo + hi) / 2, d1


def legs(x, d, short_d, wing_d):
    """x: one expiry's chain on day d. Returns (strikes LP SP SC LC, atm iv) or None."""
    p = x.pivot_table(index="strike", columns="right", values="mid").dropna()
    if len(p) < 10:
        return None
    k0 = (p.C - p.P).abs().idxmin()
    F = k0 + p.C[k0] - p.P[k0]
    T = (x.expiration.iloc[0] - d).days / 365
    K = p.index.values.astype(float)
    call = K >= F
    s, _ = iv(np.where(call, p.C, p.P), F, K, T, call)
    d1 = (np.log(F / K) + s * s * T / 2) / (s * np.sqrt(T))
    dl = np.where(call, N(d1), N(d1) - 1)
    pick = lambda m, tgt: K[m][np.abs(np.abs(dl[m]) - tgt).argmin()]
    put, cal = ~call & (dl > -0.5), call & (dl < 0.5)
    if put.sum() < 3 or cal.sum() < 3:
        return None
    sp, sc, lp, lc = pick(put, short_d), pick(cal, short_d), pick(put, wing_d), pick(cal, wing_d)
    if not lp < sp < F < sc < lc:
        return None
    return (lp, sp, sc, lc), s[np.abs(K - F).argmin()]


def run(ch, q, close, short_d=0.10, wing_d=0.05, target=0.5, vix=(15, 25)):
    days = sorted(ch.date.unique())
    by_day = dict(tuple(ch.groupby("date")))
    out, i = [], 0
    while i < len(days):
        d = days[i]
        x = by_day[d]
        ex = pd.Series(sorted(set(x.expiration)))
        dte = (ex - d).dt.days
        ex = ex[(dte >= 25) & (dte <= 35)]
        if ex.empty:
            i += 1
            continue
        e = ex.iloc[(abs((ex - d).dt.days - 30)).argmin()]
        r = legs(x[x.expiration == e], d, short_d, wing_d)
        if r is None or not (vix[0] <= r[1] * 100 < vix[1]):
            i += 1
            continue
        (lp, sp, sc, lc), atm = r
        key = [(lp, "P", 1), (sp, "P", -1), (sc, "C", -1), (lc, "C", 1)]
        try:
            qs = [q.loc[(d, e, k, rt)] for k, rt, _ in key]
        except KeyError:
            i += 1
            continue
        # sell shorts below mid, buy longs above: price = mid - sign * H * half-spread
        credit = -sum(s * (b.mid + s * H * (b.ask - b.mid)) for (_, _, s), b in zip(key, qs)) - 4 * FEE
        risk = max(sp - lp, lc - sc) - credit
        if credit <= 0 or risk <= 0:
            i += 1
            continue
        j, pnl, how = i + 1, None, "expiry"
        while j < len(days) and days[j] < e:
            try:
                qq = [q.loc[(days[j], e, k, rt)] for k, rt, _ in key]
                # cost to close: buy back shorts above mid, sell longs below
                cost = -sum(s * (b.mid - s * H * (b.mid - b.bid)) for (_, _, s), b in zip(key, qq)) + 4 * FEE
                if cost <= (1 - target) * credit:
                    pnl, how = credit - cost, "target"
                    break
            except KeyError:
                pass
            j += 1
        if pnl is None:
            S = close.asof(e)
            payoff = max(sp - S, 0) - max(lp - S, 0) + max(S - sc, 0) - max(S - lc, 0)
            pnl = credit - payoff
            j = min(j, len(days) - 1)
        out.append(dict(date=d, exp=e, vix=atm * 100, credit=credit, risk=risk, pnl=pnl, ret=pnl / risk, how=how, days=(days[j] - d).days))
        i = j + 1
    return pd.DataFrame(out)


def line(t, label):
    if len(t) < 5:
        return f"  {label:<30} n {len(t)}"
    r = t.ret
    k = max(1, len(r) // 20)
    return (f"  {label:<30} n {len(r):4d} mean {r.mean()*100:+6.1f}% median {r.median()*100:+6.1f}% win {(r>0).mean()*100:3.0f}% "
            f"w/o best 5% {r.sort_values().iloc[:-k].mean()*100:+6.1f}% worst {r.min()*100:+6.0f}% sum $ {t.pnl.sum()*100:+8.0f} "
            f"target {(t.how=='target').mean()*100:3.0f}% days {t.days.median():.0f}")


if __name__ == "__main__":
    ch = pd.concat([data.chain_at("SPY", y) for y in range(2020, 2027)])
    ch = ch[(ch.bid > 0) & (ch.ask >= ch.bid)].copy()
    ch["mid"] = (ch.bid + ch.ask) / 2
    q = ch.set_index(["date", "expiration", "strike", "right"])[["bid", "ask", "mid"]].sort_index()
    q = q[~q.index.duplicated()]
    close = data.bars("SPY", "2020-01-01").close   # raw close: SPY options settle unadjusted
    lines = [__doc__.split("\n")[0], f"chains {ch.date.min():%Y-%m-%d}..{ch.date.max():%Y-%m-%d}", ""]
    base = None
    for label, kw in [("video: 10d, wing 5d, VIX 15-25, 50%", {}), ("no VIX filter", dict(vix=(0, 999))),
                      ("VIX < 15 only", dict(vix=(0, 15))), ("VIX >= 25 only", dict(vix=(25, 999))),
                      ("16 delta", dict(short_d=0.16)), ("20 delta", dict(short_d=0.20)),
                      ("wing 3 delta", dict(wing_d=0.03)), ("hold to expiry", dict(target=1.0)), ("25% target", dict(target=0.25))]:
        t = run(ch, q, close, **kw)
        lines.append(line(t, label))
        for era, m in (("2020-22", t.date < "2023-01-01"), ("2023+", t.date >= "2023-01-01")):
            lines.append(line(t[m], f"   {era}"))
        print("\n".join(lines[-3:]), flush=True)
        if base is None:
            base = t
    t = base
    lines += ["", "video config, by year: trades, sum of return on risk %, $ per 1 lot",
              t.groupby(t.date.dt.year).agg(n=("ret", "size"), ret=("ret", lambda r: round(r.sum() * 100, 1)),
                                            usd=("pnl", lambda p: round(p.sum() * 100))).to_string(),
              "", "worst 5 trades", t.nsmallest(5, "ret")[["date", "exp", "vix", "credit", "risk", "pnl", "ret"]].round(3).to_string()]
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/condor_30dte.txt", "w").write(txt + "\n")

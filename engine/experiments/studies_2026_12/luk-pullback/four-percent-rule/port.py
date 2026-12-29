"""Portfolio backtest of Luk-style leader picking. Signals at the close, fills at the next open, 10 bp a side, idle cash earns T-bills (BIL).
Universe: S&P 500 members on that date, 50-day median dollar volume >= $100M. import only."""
import numpy as np, pandas as pd
class P: pass
def load(f):
    z = np.load(f, allow_pickle=True); p = P(); p.days = pd.DatetimeIndex(z["days"]); p.T = z["T"]; p.sec = z["sec"]
    p.o, p.h, p.l, p.c = (z[k] for k in "ohlc"); p.mem, p.dv = z["mem"], z["dv"]; p.etf = {t: (z["eo"][:, i], z["ec"][:, i]) for i, t in enumerate(z["etf"])}
    C = pd.DataFrame(p.c); L = pd.DataFrame(p.l); e = lambda n: C.ewm(span=n, adjust=False, ignore_na=True).mean().where(C.notna())
    p.e9, p.e21, p.e50, p.e150 = (e(n).values for n in (9, 21, 50, 150))
    p.elig = p.mem & (p.dv >= 1e8) & np.isfinite(p.c) & np.isfinite(C.shift(252).values)
    r = C.pct_change(fill_method=None); p.vol = r.rolling(63).std().values
    p.score = {"m63": (C / C.shift(63) - 1).values, "m126": (C / C.shift(126) - 1).values, "m252x21": (C.shift(21) / C.shift(252) - 1).values}
    p.score["m126/vol"] = p.score["m126"] / p.vol
    p.lead = (p.c > p.e50) & (p.c > p.e150)
    cp = C.shift().values; d = np.zeros(p.c.shape, bool)
    for x in (p.e9, p.e21): X = pd.DataFrame(x); d |= (x > X.shift(3).values) & (cp > X.shift().values) & (p.l < x) & (p.c > x)
    p.dip = d & p.lead
    ss = [s for s in sorted(set(p.sec)) if s]; M = np.column_stack([np.nanmean(np.where(p.elig & (p.sec == s), p.score["m63"], np.nan), axis=1) for s in ss])
    rk = (-np.nan_to_num(M, nan=-9)).argsort(1).argsort(1); p.sectop = np.zeros(p.c.shape, bool)
    for j, s in enumerate(ss): p.sectop[:, p.sec == s] = (rk[:, j] < 3)[:, None]
    q = pd.Series(p.etf["QQQ"][1]); p.reg = {"none": np.ones(len(q), bool), "200d": (q > q.rolling(200).mean()).values}
    b = pd.Series(p.etf["BIL"][1]).pct_change().fillna(0).values; p.rf = b
    p.cf = C.ffill().values; p.of = np.where(np.isfinite(p.o), p.o, C.ffill().shift().values)
    p.rkdv = (-np.where(p.elig, np.nan_to_num(p.dv), -1)).argsort(1, kind='stable').argsort(1)
    return p
def run(p, score="m126", N=10, sector=False, entry="now", exit="rank", reg="none", start="2010-02-01", cost=.001, rand=None, w="eq", lag=0, top=None, freq="W", buf=3, off=0, ban=()):
    Sc = p.score[score] if rand is None else np.random.default_rng(rand).random(p.c.shape)[::21].repeat(21, 0)[:len(p.c)]
    n = len(p.days); i0 = p.days.searchsorted(pd.Timestamp(start)); cash, sh, eq = 1.0, {}, np.ones(n); to = 0.0; ntr = 0; inv = np.zeros(n)
    buys, sells = [], []; week = np.roll(p.days.to_period(freq).asi8, off); rkdv = p.rkdv
    for i in range(i0, n):
        op = p.of[i]; cash *= 1 + p.rf[i]
        for k in sells:                                     # fills at today's open on yesterday's decisions
            v = sh.pop(k) * op[k]; cash += v * (1 - cost); to += v
        if buys:
            E = cash + sum(s * op[k] for k, s in sh.items())
            for k, f in buys:
                v = min(E * f, cash / (1 + cost))
                if v > E * .005 and np.isfinite(op[k]): sh[k] = v / op[k]; cash -= v * (1 + cost); to += v; ntr += 1
        val = sum(s * p.cf[i][k] for k, s in sh.items()); eq[i] = cash + val; inv[i] = val / eq[i]
        j = i - lag; c = p.c[j]; el = p.elig[j] & np.isfinite(Sc[j]) & (True if top is None else rkdv[j] < top); on = p.reg[reg][j]; wk = i + 1 < n and week[i + 1] != week[i]
        s = np.where(el & p.lead[j], Sc[j], -np.inf) if rand is None else np.where(el, Sc[j], -np.inf)
        if ban: s[list(ban)] = -np.inf
        order = np.argsort(-s); order = order[np.isfinite(s[order])]
        keep = set(order[:buf * N]) if (exit == "rank" and wk) else None
        sells = [k for k in sh if not on or not np.isfinite(p.c[i][k]) or (keep is not None and k not in keep) or
                 (exit == "e21" and c[k] < p.e21[j][k]) or (exit == "e50" and c[k] < p.e50[j][k]) or (exit != "rank" and not p.mem[j][k])]
        buys = []; free = N - len(sh) + len(sells)
        if on and free > 0 and (wk or entry == "dip"):
            cand = order[:3 * N] if entry == "dip" else order[:N]
            for k in cand:
                if free == 0: break
                if k in sh or k in sells or (sector and not p.sectop[j][k]) or (entry == "dip" and not p.dip[j][k]): continue
                f = 1 / N if w == "eq" else min(2 / N, .02 / N / max(p.vol[j][k], .005)); buys.append((k, f)); free -= 1
    r = pd.Series(eq, p.days).iloc[i0:].pct_change().dropna(); r.attrs = dict(turn=to / (len(r) / 252) / 1, ntr=ntr, inv=inv[i0:].mean()); return r
def stats(r, rf):
    x = r - rf.reindex(r.index); g = (1 + r).cumprod(); return dict(cagr=(g.iloc[-1] ** (252 / len(r)) - 1) * 100, sharpe=x.mean() / x.std() * 252 ** .5, dd=(g / g.cummax().clip(lower=1) - 1).min() * 100)

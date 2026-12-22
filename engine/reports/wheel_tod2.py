"""Time of day for QQQ 7-day 0.20-delta puts, tested several ways on ThetaData 5-minute chains (all 2020-03+ sessions):
(1) held: sell the 0.20-delta put picked at mark m (spot from put-call parity at m) at its bid, hold to expiry,
    vs the backtest's close sale (EOD surface, same expiry), P&L in % of strike;
(2) intraday: sell that put at m's bid and buy it back at 15:55 (ask, and mid-to-mid for reference), by year and by
    what is known at m (overnight gap, previous day, IV level, weekday);
(3) the final wheel's own puts: same-contract gap, delta-matched morning sale to expiry, and on expiry days the old put
    bought back at m's ask first, turned into an approximate CAGR (trade P&L differences compounded into the equity).
Strike paths after a different fill (assignment changes) are not simulated."""
import os
import dataclasses, sys
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

MARKS = ["09:45", "10:00", "10:30", "11:00", "12:00", "14:00", "15:30", "15:45"]
END = "15:55"
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, S = bt.t['QQQ'], bt.t['QQQ'].close
sess = pd.DatetimeIndex(bt.sessions)


def chain(d, x):
    c = data.chain_5m('QQQ', d.date().isoformat(), x)
    if c is None or not len(c):
        return None
    c = c.assign(hm=pd.to_datetime(c.timestamp.astype(str).str[:19]).dt.strftime("%H:%M"), strike=c.strike.astype(float))
    return c[(c.bid > 0) & (c.ask >= c.bid)]


def at(c, hm, d, x):
    """Puts at hm with spot (put-call parity at the strike where |C - P| is smallest), IV and |delta|."""
    q = c[c.hm == hm]
    p, k = q[q.right == "P"].set_index("strike"), q[q.right == "C"].set_index("strike")
    j = p.index.intersection(k.index)
    if len(j) < 3:
        return None, None
    T = ((pd.Timestamp(x) + pd.Timedelta(hours=16)) - (d + pd.Timedelta(hours=int(hm[:2]), minutes=int(hm[3:])))).total_seconds() / vol.YEAR_SECONDS
    r = bt.rate.get(d, 0)
    diff = (k.loc[j, "bid"] + k.loc[j, "ask"] - p.loc[j, "bid"] - p.loc[j, "ask"]) / 2
    a = diff.abs().idxmin()
    s = diff[a] + a * np.exp(-r * T)
    p = p.assign(iv=vol.implied_vol((p.bid + p.ask) / 2, s, p.index, T, "P", r))
    p = p.assign(delta=np.abs(vol.bs_delta(s, p.index, T, p.iv.fillna(0.3), "P", r)))
    return p.dropna(subset=["iv"]), s


def p20(p):
    return p.iloc[(p.delta - 0.20).abs().argmin()]


def pay(k, x):
    x = pd.Timestamp(x)
    return max(k - S[x], 0.0) if x in S.index else np.nan


# (1) + (2): every session
rows = []
for i, d in enumerate(sess):
    surf = t.surface(d, "P", bt.rate.get(d, 0))
    e = pick(surf, 0.20, 7, (0.10, 0.30), bt.cfg.costs) if surf is not None else None
    if e is None or pd.Timestamp(e.expiration) > sess[-1]:
        continue
    c = chain(d, e.expiration)
    if c is None:
        continue
    end = c[(c.hm == END) & (c.right == "P")].set_index("strike")
    row = dict(d=d, x=e.expiration, eod=(e.bid - pay(e.strike, e.expiration)) / e.strike, prev=S.iloc[S.index.get_loc(d) - 1])
    for m in MARKS:
        p, s = at(c, m, d, e.expiration)
        if p is None or not len(p):
            continue
        o = p20(p)
        row[m + " held"] = (o.bid - pay(o.name, e.expiration)) / o.name
        if o.name in end.index:
            row[m + " intraday"] = (o.bid - end.ask[o.name]) / o.name
            row[m + " intraday mid"] = ((o.bid + o.ask) - (end.bid[o.name] + end.ask[o.name])) / 2 / o.name
        if m == "09:45":
            row.update(spot=s, iv=o.iv, spread=(o.ask - o.bid) / o.bid)
    rows.append(row)
    if i % 100 == 0:
        print(d.date(), len(rows), flush=True)
df = pd.DataFrame(rows).set_index("d")
_tmp = str("engine/live/state/tod2_days.csv") + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, "engine/live/state/tod2_days.csv")
df["gap"] = df.spot / df.prev - 1
df["prev_ret"] = df.prev / S.shift(2).reindex(df.index) - 1


def line(name, v, ov=1):   # ov: sessions each trade overlaps (held to a ~7-day expiry = 5), effective n = n / ov
    v = v.dropna() * 100
    tt = v.mean() / v.std() * np.sqrt(len(v) / ov) if len(v) > 1 else np.nan
    return f"  {name:34s} n {len(v):4d}  mean {v.mean():+.4f}%  median {v.median():+.4f}%  win {(v > 0).mean():.0%}  t {tt:+.2f}"


print("\n(1) sell a 0.20-delta 7-day put at the mark, hold to expiry, P&L % of strike per trade (every session)")
print(line("close (EOD surface)", df.eod, 5))
for m in MARKS:
    print(line(m + " held", df[m + " held"], 5))
    print(line(m + " held minus close", df[m + " held"] - df.eod, 5))
print("\n(2) sell at the mark, buy back at 15:55 (bid in, ask out; mid-to-mid below), % of strike per day")
for m in MARKS:
    print(line(m + " intraday", df[m + " intraday"]))
    print(line(m + " intraday mid", df[m + " intraday mid"]))
v = df["09:45 intraday"]
print("  09:45 intraday by condition:")
for name, mask in (("year " + str(y), df.index.year == y) for y in sorted(set(df.index.year))):
    print("  " + line(name, v[mask]))
for name, mask in (("gap down < -0.5%", df.gap < -0.005), ("gap -0.5..0.5%", df.gap.abs() <= 0.005), ("gap up > 0.5%", df.gap > 0.005),
                   ("previous day down", df.prev_ret < 0), ("previous day up", df.prev_ret >= 0),
                   ("IV above median", df.iv > (ivm := df.iv.expanding(20).median().shift(1))), ("IV below median", df.iv <= ivm),   # median of past sessions only (was full-sample: look-ahead)
                   ("spread < 5% of bid", df.spread < 0.05), ("spread >= 5% of bid", df.spread >= 0.05)):
    print("  " + line(name, v[mask]))
for wd, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"]):
    print("  " + line(name, v[df.index.weekday == wd]))

# (3) the final wheel's own puts
e0, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]
e0 = e0.reindex(sess).ffill()
sold = [l for l in log if l[1] == "sold P"]
prev_put = {}
last = None
for l in sold:
    prev_put[l[0]] = last; last = l
out = []
for g, _, k, bid, x in sold:
    if pd.Timestamp(x) > sess[-1]:
        continue
    c = chain(g, x)
    if c is None:
        continue
    old = prev_put[g]
    expiry = old is not None and pd.Timestamp(old[4]) == g
    oc = chain(g, g) if expiry else None
    n = max(1, int(e0[:g].iloc[-2] // (100 * k))) if len(e0[:g]) > 1 else 1
    r = dict(g=g, x=pd.Timestamp(x), kind="expiry day" if expiry else "next", n=n)
    for m in MARKS:
        p, s = at(c, m, g, x)
        if p is None or not len(p):
            continue
        same = p[np.isclose(p.index, k)]
        if len(same):
            r[m + " same"] = same.bid.iloc[0] - bid
        o = p20(p)
        r[m + " matched"] = (o.bid - pay(o.name, x)) - (bid - pay(k, x))
        if expiry:
            ob = oc[(oc.hm == m) & (oc.right == "P") & np.isclose(oc.strike, old[2])] if oc is not None else []
            # buying the old put back at m's ask instead of letting it expire at the close
            r[m + " buyback"] = -(ob.ask.iloc[0] - pay(old[2], g)) if len(ob) else np.nan
    out.append(r)
w = pd.DataFrame(out)
_tmp = str("engine/live/state/tod2_wheel.csv") + ".tmp"
w.to_csv(_tmp, index=False)
os.replace(_tmp, "engine/live/state/tod2_wheel.csv")
print(f"\n(3) final wheel puts: {len(w)} ({(w.kind == 'next').sum()} next session, {(w.kind == 'expiry day').sum()} expiry day), $ per share")
for kind, s in w.groupby("kind"):
    for m in MARKS:
        cols = [c for c in (m + " same", m + " matched", m + " buyback") if c in s]
        print(f"  {kind:10s} {m}: " + ", ".join(f"{c.split()[1]} mean {s[c].mean():+.3f} median {s[c].median():+.3f} win {(s[c] > 0).mean():.0%}" for c in cols))


def adjusted(gain):
    """Equity with each trade's $ gain (per share x 100 x n) compounded in at its expiry."""
    f = pd.Series(1.0, sess)
    for (_, r), gv in zip(w.iterrows(), gain):
        if np.isfinite(gv) and r.x in f.index:
            f[r.x:] *= 1 + gv * 100 * r.n / e0[r.x]
    return e0 * f


fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print("\napprox. CAGR / Sharpe / max DD of the final wheel with its puts sold at the mark (delta-matched, to expiry)")
print(f"  {'close (backtest)':44s} {fs(e0)}")
for m in MARKS:
    nx = np.where(w.kind == "next", w[m + " matched"], 0.0)
    print(f"  {m + ' on next-session puts only':44s} {fs(adjusted(nx))}")
    if m + " buyback" in w:
        ex = np.where(w.kind == "expiry day", w[m + " matched"] + w[m + " buyback"], 0.0)
        print(f"  {m + ' all puts (expiry days: buy old back)':44s} {fs(adjusted(np.nan_to_num(nx) + np.nan_to_num(ex)))}")

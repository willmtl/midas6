"""Put vs call implied vol during the day (ThetaData 5-minute QQQ chains, the ~7-day expiry the backtest picks each session):
the 0.20-delta put IV minus the 0.20-delta call IV (wing skew) and the ATM put minus call IV at each mark, how much it moves
inside the day, and whether a timing rule on it beats selling at 15:45: sell the 0.20 put (or call) at the first mark where
its side is richer than at the previous close (skew above yesterday's 15:45 value for the put, below for the call),
else at 15:45, held to expiry, P&L in % of strike. Spot from put-call parity at each mark (wheel_tod2.at)."""
import os
import dataclasses
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import Backtest, pick
from engine.config import Config

MARKS = ["09:45", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00", "15:30", "15:45"]
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, S = bt.t['QQQ'], bt.t['QQQ'].close
sess = pd.DatetimeIndex(bt.sessions)


def side(q, s, T, r, right):
    q = q[q.right == right].set_index("strike")
    q = q.assign(iv=vol.implied_vol((q.bid + q.ask) / 2, s, q.index, T, right, r)).dropna(subset=["iv"])
    return q.assign(delta=np.abs(vol.bs_delta(s, q.index, T, q.iv, right, r)))


rows = []
for i, d in enumerate(sess):
    e = pick(t.surface(d, "P", bt.rate.get(d, 0)), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
    if e is None or pd.Timestamp(e.expiration) > sess[-1]:
        continue
    c = data.chain_5m('QQQ', d.date().isoformat(), e.expiration)
    if c is None or not len(c):
        continue
    c = c.assign(hm=pd.to_datetime(c.timestamp.astype(str).str[:19]).dt.strftime("%H:%M"), strike=c.strike.astype(float))
    c = c[(c.bid > 0) & (c.ask >= c.bid)]
    sx, r = S.get(pd.Timestamp(e.expiration), np.nan), bt.rate.get(d, 0)
    for m in MARKS:
        q = c[c.hm == m]
        p, k = q[q.right == "P"].set_index("strike"), q[q.right == "C"].set_index("strike")
        j = p.index.intersection(k.index)
        if len(j) < 5:
            continue
        T = ((pd.Timestamp(e.expiration) + pd.Timedelta(hours=16)) - (d + pd.Timedelta(hours=int(m[:2]), minutes=int(m[3:])))).total_seconds() / vol.YEAR_SECONDS
        diff = (k.loc[j, "bid"] + k.loc[j, "ask"] - p.loc[j, "bid"] - p.loc[j, "ask"]) / 2
        a = diff.abs().idxmin(); s = diff[a] + a * np.exp(-r * T)
        P, C = side(q, s, T, r, "P"), side(q, s, T, r, "C")
        if len(P) < 3 or len(C) < 3:
            continue
        p20, c20 = P.iloc[(P.delta - 0.20).abs().argmin()], C.iloc[(C.delta - 0.20).abs().argmin()]
        pa, ca = P.iloc[(P.delta - 0.50).abs().argmin()], C.iloc[(C.delta - 0.50).abs().argmin()]
        rows.append(dict(d=d, m=m, wing=p20.iv - c20.iv, atm=pa.iv - ca.iv,
                         put=(p20.bid - max(p20.name - sx, 0)) / p20.name, call=(c20.bid - max(sx - c20.name, 0)) / c20.name))
    if i % 100 == 0:
        print(d.date(), len(rows), flush=True)
df = pd.DataFrame(rows)
_tmp = str("engine/live/state/tod_skew.csv") + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, "engine/live/state/tod_skew.csv")
w = df.pivot(index="d", columns="m", values="wing")
print(f"\nsessions {len(w)}; wing skew (0.20 put IV - 0.20 call IV, vol points) and ATM put - call IV by mark:")
for m in MARKS:
    s = df[df.m == m]
    print(f"  {m}: wing mean {s.wing.mean() * 100:+.2f} median {s.wing.median() * 100:+.2f} | atm mean {s.atm.mean() * 100:+.2f} "
          f"put>call {(s.atm > 0).mean():.0%}")
rng = w.max(axis=1) - w.min(axis=1)
print(f"  intraday range of wing skew: median {rng.median() * 100:.2f} vol pts, 90th pct {rng.quantile(0.9) * 100:.2f}")

prev = w["15:45"].shift(1)
P, C = df.pivot(index="d", columns="m", values="put"), df.pivot(index="d", columns="m", values="call")
for name, val, rich in (("put", P, lambda v: v > prev), ("call", C, lambda v: v < prev)):
    hit = pd.concat({m: rich(w[m]) for m in MARKS[:-1]}, axis=1).fillna(False)
    first = hit.idxmax(axis=1).where(hit.any(axis=1), "15:45")
    rule = pd.Series([val.at[d, m] if m in val.columns else np.nan for d, m in first.items()], first.index)
    base = val["15:45"]
    diff = (rule - base).dropna() * 100
    print(f"\nsell the 0.20 {name} at the first mark its side is richer than yesterday's close (else 15:45), held to expiry:")
    # daily sales held ~7 days overlap (shared expiry payoffs): effective n = n / 5 for the t-stat
    print(f"  15:45 mean {base.mean() * 100:+.4f}% | rule mean {rule.mean() * 100:+.4f}% | rule - 15:45 mean {diff.mean():+.4f}% "
          f"t {diff.mean() / diff.std() * np.sqrt(len(diff) / 5):+.2f} n {len(diff)} | early sale on {(first != '15:45').mean():.0%}")
    for y in sorted(set(diff.index.year)):
        v = diff[diff.index.year == y]
        print(f"    {y}: {v.mean():+.4f}% n {len(v)}")

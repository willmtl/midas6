"""List 12 #1, #2, #5 on the QQQ 5-minute chains (chain5m: 5-minute NBBO snapshots of one expiry per file, 2020-2026),
spot = close of the QQQ 5-minute bar ending at the snapshot. Puts only, expiries 3-12 DTE (the live wheel's).
#1 synchronized quotes: a contract is stale at 15:50 when its bid and ask are unchanged from 15:45 while delta x the spot move
   since 15:45 is worth more than one tick ($0.01); the wheel pick (0.20 |delta|, spread <= 10% of mid) is scored held to
   expiry with and without the stale days. shortcut: snapshots carry no quote timestamp, so "unchanged while the stock moved"
   stands in for "not refreshed"; a refreshed quote that lands on the same prices counts as stale (biased toward more stale).
#2 opening chain: firm strike = bid > 0, ask > bid, spread <= max(10% of mid, $0.05), within 3% of spot. Ready = first
   snapshot from 09:35 with >= 90% of the firm count at 10:30. The 0.20 |delta| put chosen at 09:35 (fixed) vs the 0.20 put
   chosen at the ready time, sold at the bid, held to expiry; the move missed while waiting is in the price.
#5 leg order on a 0.20 / 0.10 |delta| put credit spread (short leg + protection) picked at 15:35: simultaneous at 15:50
   (short at bid, long at ask) vs hedge-first (long at 15:35 ask, short at 15:50 bid) vs short-first (short 15:35 bid, long
   15:50 ask); the second leg is abandoned when it has no firm quote at 15:50 (first leg closed at its 15:50 natural)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
from _l12 import chain5m_files, spot5m, settle_px, rate, iv, bs, split, OUT, YEAR

px = settle_px(); R = rate().reindex(pd.date_range("2019-12-01", "2027-01-31")).ffill()
S1, S2, S5 = [], [], []
for f in chain5m_files():
    nm = os.path.basename(f)[:-8]
    d0, e0 = nm.split("_")[-2:]
    day, exp = pd.Timestamp(d0), pd.Timestamp(e0)
    dte = (exp - day).days
    if not 3 <= dte <= 12 or exp not in px.index or nm.count("_") > 1:
        continue
    b = spot5m(day)
    if b is None:
        continue
    sp = pd.Series(b.close.values, b.index + pd.Timedelta(minutes=5))   # value at the end of each bar
    sp.index = sp.index.strftime("%H:%M")
    q = pd.read_parquet(f)
    q = q[q.right == "P"].copy()
    q["hm"] = q.timestamp.dt.strftime("%H:%M")
    q = q[q.hm.isin(["09:35", "09:40", "09:45", "09:50", "09:55", "10:00", "10:05", "10:10", "10:15", "10:20", "10:25",
                     "10:30", "15:35", "15:45", "15:50"])]
    q["S"] = q.hm.map(sp)
    q = q[q.S.notna()]
    if q.empty:
        continue
    q["T"] = ((exp + pd.Timedelta(hours=16)) - q.timestamp.dt.tz_localize(None)).dt.total_seconds() / YEAR
    r = R.get(day, 0.02)
    q["mid"] = (q.bid + q.ask) / 2
    q["firm"] = (q.bid > 0) & (q.ask > q.bid) & ((q.ask - q.bid) <= np.maximum(0.10 * q.mid, 0.05))
    q["ivm"] = iv(q.mid.values, q.S.values, q.strike.values, q["T"].values, np.ones(len(q), bool), r)
    q["dl"] = np.abs(bs(q.S.values, q.strike.values, q["T"].values, q.ivm.values, True, r)[1])
    Sx = px[exp]
    g = {h: x.set_index("strike") for h, x in q.groupby("hm")}

    def pick(h, delta=0.20, tight=True):
        x = g.get(h)
        if x is None:
            return None
        x = x[x.firm & x.dl.notna() & (x.index <= x.S)] if tight else x
        if x.empty:
            return None
        return x.index[(x.dl - delta).abs().argmin()]

    # 1 stale quotes at 15:50
    if "15:45" in g and "15:50" in g:
        a, z = g["15:45"], g["15:50"]
        j = z.join(a[["bid", "ask", "S"]], rsuffix="_0", how="inner")
        j["stale"] = (j.bid == j.bid_0) & (j.ask == j.ask_0) & (j.dl * (j.S - j.S_0).abs() > 0.01)
        k = pick("15:50")
        if k is not None and k in j.index:
            o = j.loc[k]
            S1.append(dict(date=day, stale=bool(o.stale), stale_share=j.loc[j.firm & (j.index <= j.S), "stale"].mean(),
                           move=abs(o.S / o.S_0 - 1), pnl_bid=(o.bid - max(k - Sx, 0)) / k * 100,
                           pnl_mid=(o.mid - max(k - Sx, 0)) / k * 100))
    # 2 opening chain
    op = [h for h in g if h < "10:31"]
    if "09:35" in g and "10:30" in g:
        near = {h: int((g[h].firm & ((g[h].index / g[h].S - 1).abs() <= 0.03)).sum()) for h in op}
        ref = near["10:30"]
        ready = next((h for h in sorted(op) if near[h] >= 0.9 * ref), None) if ref else None
        k0, k1 = pick("09:35"), (pick(ready) if ready else None)
        if k0 is not None and k1 is not None:
            o0, o1 = g["09:35"].loc[k0], g[ready].loc[k1]
            S2.append(dict(date=day, ready=ready, firm935=near["09:35"], ref=ref,
                           pnl_fixed=(o0.bid - max(k0 - Sx, 0)) / k0 * 100, pnl_wait=(o1.bid - max(k1 - Sx, 0)) / k1 * 100,
                           half_fixed=(o0.ask - o0.bid) / 2 / k0 * 100, half_wait=(o1.ask - o1.bid) / 2 / k1 * 100,
                           move=o1.S / o0.S - 1))
    # 5 leg order
    if "15:35" in g and "15:50" in g:
        ks, kl = pick("15:35", 0.20), pick("15:35", 0.10)
        a, z = g["15:35"], g["15:50"]
        if ks is not None and kl is not None and ks != kl and ks in z.index and kl in z.index:
            simf = bool(z.loc[ks].firm and z.loc[kl].firm)
            sim = z.loc[ks].bid - z.loc[kl].ask
            hf = (z.loc[ks].bid - a.loc[kl].ask) if z.loc[ks].firm else (z.loc[kl].bid - a.loc[kl].ask)   # abandoned: sell long back
            sf = (a.loc[ks].bid - z.loc[kl].ask) if z.loc[kl].firm else (a.loc[ks].bid - z.loc[ks].ask)   # abandoned: buy short back
            pay = max(ks - Sx, 0) - max(kl - Sx, 0)
            w = ks - kl
            S5.append(dict(date=day, sim_ok=simf, hf_ab=not z.loc[ks].firm, sf_ab=not z.loc[kl].firm,
                           sim=sim / w * 100, hf=hf / w * 100, sf=sf / w * 100,
                           pnl_sim=(sim - pay) / w * 100, pnl_hf=(hf - (pay if z.loc[ks].firm else 0)) / w * 100,
                           pnl_sf=(sf - (pay if z.loc[kl].firm else 0)) / w * 100, move=z.loc[ks].S / a.loc[ks].S - 1))

F = lambda d: d.to_string(float_format=lambda v: f"{v:.4f}")
out = [__doc__]
d1 = pd.DataFrame(S1)
d1.to_csv(f"{OUT}/stale.csv", index=False)
out += [f"\n#1 wheel picks with 15:45 and 15:50 snapshots: {len(d1)}; pick stale on {100 * d1.stale.mean():.1f}%; "
        f"median share of firm OTM puts stale per day {100 * d1.stale_share.median():.1f}% (q90 {100 * d1.stale_share.quantile(.9):.1f}%)",
        "all picks, pnl per $100 strike sold at the bid:", F(split(d1, "pnl_bid")),
        "fresh picks only:", F(split(d1[~d1.stale], "pnl_bid")), "stale picks only:", F(split(d1[d1.stale], "pnl_bid"))]
d2 = pd.DataFrame(S2)
d2.to_csv(f"{OUT}/open_fill.csv", index=False)
d2["gain"] = d2.pnl_wait - d2.pnl_fixed
d2["half_saved"] = d2.half_fixed - d2.half_wait
out += [f"\n#2 days {len(d2)}; ready at 09:35 on {100 * (d2.ready == '09:35').mean():.1f}%; ready time counts:\n"
        + d2.ready.value_counts().sort_index().to_string(),
        f"median firm strikes within 3% at 09:35 {d2.firm935.median():.0f} vs 10:30 {d2.ref.median():.0f}",
        "wait minus fixed, pnl per $100 strike (sold at bid, held to expiry), all days:", F(split(d2, "gain")),
        "days not ready at 09:35:", F(split(d2[d2.ready != "09:35"], "gain")),
        "half-spread saved by waiting, per $100 strike, days not ready at 09:35:", F(split(d2[d2.ready != "09:35"], "half_saved")),
        "fixed 09:35 entry pnl:", F(split(d2, "pnl_fixed")), "15:50-style ready entry pnl:", F(split(d2, "pnl_wait"))]
d5 = pd.DataFrame(S5)
d5.to_csv(f"{OUT}/leg_order.csv", index=False)
out += [f"\n#5 spreads {len(d5)}; second leg not firm at 15:50: hedge-first {100 * d5.hf_ab.mean():.1f}%, "
        f"short-first {100 * d5.sf_ab.mean():.1f}%, both legs firm for simultaneous {100 * d5.sim_ok.mean():.1f}%",
        "entry credit per $100 of width: simultaneous", F(split(d5, "sim")), "hedge-first minus simultaneous:",
        F(split(d5.assign(x=d5.hf - d5.sim), "x")), "short-first minus simultaneous:", F(split(d5.assign(x=d5.sf - d5.sim), "x")),
        "held-to-expiry pnl per $100 width: simultaneous", F(split(d5, "pnl_sim")), "hedge-first", F(split(d5, "pnl_hf")),
        "short-first", F(split(d5, "pnl_sf"))]
txt = "\n".join(out); print(txt)
open(f"{OUT}/intraday.txt", "w").write(txt)

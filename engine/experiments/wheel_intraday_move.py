"""Act intraday when QQQ moves +/-X% from the prior close (first 5-min bar past X) while the live wheel's put is open
(sale day < d < expiry). Down + put in profit and spot below sale spot (the +roll condition): roll at that bar (buy back
old, sell new 0.20-delta put in the expiry the close pick takes) vs the same roll at d's close. Up + put in profit:
take + re-sell at that bar vs at d's close vs hold the old put. ThetaData chain_5m NBBO, slip 0.25 of spread, $0.65
per contract leg; every put held to expiry at intrinsic. P&L per share, and per year of equity as P&L / strike."""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import pick
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_gated_put_check import quote, t, bt, sess, S

slip, fee = 0.25, 0.0065
sell, buy = (lambda q: q.bid - slip * (q.ask - q.bid) - fee), (lambda q: q.ask + slip * (q.ask - q.bid) + fee)
earn = ~pd.Series(earnings_block(bt.sessions), sess)
_, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn)
puts = [l for l in log if l[1] == 'sold P' and pd.Timestamp(l[4]) <= sess[-1]]
pay = lambda k, x: max(k - S[pd.Timestamp(x)], 0)
yrs = (sess[-1] - sess[0]).days / 365.25
print(f"{len(puts)} live puts", flush=True)


def new_put(d, slot=None, sp=None):
    """New 0.20-delta put in the expiry the close pick takes: (credit after costs, payoff at expiry, strike) at the close or a 5-min slot."""
    row = pick(t.surface(d, 'P', bt.rate.get(d, 0)), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
    if row is None or pd.Timestamp(row.expiration) > sess[-1]:   # expiry past the data: no settle
        return None
    if slot is None:
        return sell(row), pay(row.strike, row.expiration), row.strike
    z = data.chain_5m('QQQ', d.date(), pd.Timestamp(row.expiration).date())
    z = z[(z.right == 'P') & (z.bid > 0) & (z.ask >= z.bid) & (z.timestamp.dt.strftime('%H:%M') == slot)]
    if z.empty:
        return None
    T = ((pd.Timestamp(row.expiration).tz_localize('America/New_York') + pd.Timedelta(hours=16) - z.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
    r = bt.rate.get(d, 0)
    z = z.assign(ad=np.abs(vol.bs_delta(sp, z.strike, T, vol.implied_vol((z.bid + z.ask) / 2, sp, z.strike, T, 'P', r), 'P', r))).dropna(subset=['ad'])
    if z.empty:
        return None
    a = z.loc[(z.ad - 0.20).abs().idxmin()]
    return sell(a), pay(a.strike, row.expiration), a.strike


rows = []
for X in (0.01, 0.015, 0.02):
    for f, _, k, prem, x in puts:
        f, x = pd.Timestamp(f), pd.Timestamp(x)
        spot0 = S[f]
        for d in sess[(sess > f) & (sess < x)]:
            try:
                b = data.bars_5m('QQQ', d.date())
            except Exception:
                continue
            if b.empty:
                continue
            px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
            prev = S[sess[sess.get_loc(d) - 1]]
            m = px[px.index < '15:55'] / prev - 1
            hit = m[(m <= -X) | (m >= X)]
            if hit.empty:
                continue
            slot, up = hit.index[0], hit.iloc[0] > 0
            sp = float(px[slot])
            if not up and sp >= spot0:
                continue
            try:
                oc = data.chain_5m('QQQ', d.date(), x.date())
            except Exception:
                break
            oq = oc[(oc.right == 'P') & (oc.strike == k) & (oc.timestamp.dt.strftime('%H:%M') == slot)]
            cq = quote(d, 'P', k, x, buy)
            if oq.empty or np.isnan(cq) or oq.ask.iloc[0] >= prem:
                break
            ni, nc = new_put(d, slot, sp), new_put(d)
            if ni is None or nc is None:
                break
            hold = prem - pay(k, x)
            intra = prem - buy(oq.iloc[0]) + ni[0] - ni[1]
            close = prem - cq + nc[0] - nc[1]
            T = vol.year_frac(pd.Timestamp(f"{d.date()} {slot}").tz_localize('America/New_York'), x)
            iv = vol.implied_vol((oq.bid.iloc[0] + oq.ask.iloc[0]) / 2, sp, k, T, 'P', bt.rate.get(d, 0))
            rows.append(dict(X=X, side='up' if up else 'down', d=d, slot=slot, k=k, intra=intra, close=close, hold=hold, extra=nc[0] - nc[1],
                             left=int(((sess > d) & (sess <= x)).sum()), first=d == sess[sess > f][0],
                             delta=abs(float(vol.bs_delta(sp, k, T, iv, 'P', bt.rate.get(d, 0))))))
            break                                                       # one action per put: the first trigger
r = pd.DataFrame(rows)
for (X, side), z in r.groupby(['X', 'side']):
    dl = z.intra - z.close
    tt = dl.mean() / dl.std() * np.sqrt(len(dl)) if len(dl) > 2 else np.nan
    print(f"{X:.1%} {side:4s} n {len(z):3d} | intraday ${z.intra.mean():+.3f} close ${z.close.mean():+.3f} hold old ${z.hold.mean():+.3f} | "
          f"intra - close ${dl.mean():+.3f} t {tt:+.2f} win {(dl > 0).mean():.0%} | equity {(dl / z.k).sum() / yrs:+.2%}/yr | "
          f"median slot {sorted(z.slot)[len(z) // 2]} | IS/OOS diff ${dl[z.d <= '2023-12-31'].mean():+.3f}/${dl[z.d > '2023-12-31'].mean():+.3f}", flush=True)

# Up moves split by sessions left to expiry, first session after the sale, and the old put's delta at the trigger bar.
u = r[r.side == 'up'].assign(dbin=lambda z: pd.cut(z.delta, [0, 0.05, 0.10, 0.20, 1]))
for col in ('left', 'first', 'dbin'):
    for (X, v), z in u.groupby(['X', col], observed=True):
        dl = z.intra - z.hold
        print(f"up {X:.1%} {col} {v}: n {len(z):3d} | intraday ${z.intra.mean():+.3f} close ${z.close.mean():+.3f} hold ${z.hold.mean():+.3f} | "
              f"intra - hold ${dl.mean():+.3f} t {dl.mean() / dl.std() * np.sqrt(len(dl)) if len(dl) > 2 else np.nan:+.2f} win {(dl > 0).mean():.0%}", flush=True)

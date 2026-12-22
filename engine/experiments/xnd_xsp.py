"""Two add-ons to the final QQQ wheel (0.20-delta 7-day puts, +roll, earnings skip) at a fixed $208,623 balance.
(1) XND leftover: on each wheel put sale, the cash whole QQQ contracts leave (CAP - n x strike x 100) sells XND
    (cash-settled Nasdaq-100 / 100) puts, same expiry, same moneyness as the QQQ put, contracts = leftover // (XND
    strike x 100) (full strike as collateral, which still earns T-bills), sold at the bid, $1.00/contract all-in fees,
    settled at intrinsic on the expiry close; one XND position at a time. 2020-2026 priced from the QQQ put bid scaled
    by NDX/100 / QQQ (QQQ's own spread); 2025 also from real XND quotes (only cached XND year).
(2) Put-spread hedge on each wheel put: buy the put at the short strike's moneyness minus a, sell the one 5% lower, same
    expiry, on QQQ or XSP (spot = FRED SP500 / 10), long at the ask, short at the bid, notional = the QQQ put's
    (fractional XSP contracts). Payoff = intrinsic at expiry; QQQ loss = the short put's intrinsic at its expiry.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/xnd_xsp.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.leftover import bt, blk, CAP
from engine.experiments.wheel import wheel, rules, stats

FEE = 1.00
rd = lambda s: pd.read_csv(f"engine/reports/{s}.csv", index_col=0, parse_dates=True).iloc[:, 0].apply(pd.to_numeric, errors="coerce").ffill()
sess = pd.DatetimeIndex(bt.sessions)
Q = bt.t['QQQ'].close
X = (rd("NASDAQ100") / 100).reindex(sess).ffill()
P = (rd("SP500") / 10).reindex(sess).ffill()
eq, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk)
ent = pd.DataFrame([r[:5] for r in log if len(r) == 5 and r[1] == "sold P"], columns=["f", "a", "k", "bid", "exp"])
ent["exp_s"] = [sess[np.searchsorted(sess, e, side="right") - 1] for e in ent.exp]
ent = ent[ent.exp <= sess[-1]]  # exp_s is clipped to sess[-1]; skip expiries past the data
ent["n"] = (CAP // (ent.k * 100)).astype(int)
ent["left"] = CAP - ent.n * ent.k * 100
ent["m"] = ent.k / Q.reindex(ent.f).values
ent["qloss"] = np.maximum(ent.k - Q.reindex(ent.exp_s).values, 0) * 100 * ent.n
ent["spx"] = P.reindex(ent.exp_s).values / P.reindex(ent.f).values - 1
ent["ndx"] = X.reindex(ent.exp_s).values / X.reindex(ent.f).values - 1
y26 = ent[ent.f.dt.year == 2026]
print(f"put entries {len(ent)}; 2026: {len(y26)}, leftover >= $25k in {(y26.left >= 25000).sum()}; leftover mean "
      f"${ent.left.mean():,.0f} (2026 ${y26.left.mean():,.0f}); finished ITM {(ent.qloss > 0).sum()}, of them SPX down "
      f"{(ent[ent.qloss > 0].spx < 0).sum()}, SPX down >= 2% {(ent[ent.qloss > 0].spx <= -0.02).sum()}")

chains = {}
def chain(tk, d):
    if (tk, d.year) not in chains:
        c = data.chain_eod(tk, d.year); chains[tk, d.year] = {k: g for k, g in c[c.right == "P"].groupby("date")}
    return chains[tk, d.year].get(d)

def leg(tk, d, exp, k, tol=0.01):
    g = chain(tk, d)
    if g is None:
        return None
    g = g[(g.expiration == exp) & (g.ask > 0)]
    if g.empty:
        return None
    r = g.iloc[(g.strike - k).abs().argmin()]
    return r if abs(r.strike / k - 1) <= tol else None

# (1) XND on the leftover
rows, busy = [], pd.Timestamp(0)
for e in ent.itertuples():
    if e.f <= busy:
        continue
    kx = e.m * X[e.f]; nx = int(e.left // (kx * 100))
    q = leg('QQQ', e.f, e.exp, e.k)
    if not nx or q is None:
        continue
    busy = e.exp_s; pay = max(kx - X[e.exp_s], 0)
    r = dict(f=e.f, exp_s=e.exp_s, nx=nx, coll=nx * kx * 100, pnl=nx * 100 * (q.bid * X[e.f] / Q[e.f] - pay) - FEE * nx,
             spr_q=(q.ask - q.bid) / ((q.ask + q.bid) / 2) if q.ask + q.bid else np.nan)
    if e.f.year == 2025:
        z = leg('XND', e.f, e.exp, kx, 0.02)
        if z is not None:
            r |= dict(pnl_real=nx * 100 * (z.bid - max(z.strike - X[e.exp_s], 0)) - FEE * nx,
                      spr_x=(z.ask - z.bid) / ((z.ask + z.bid) / 2) if z.ask + z.bid else np.nan)
    rows.append(r)
x = pd.DataFrame(rows)
x["ret"] = x.pnl / x.coll
t = lambda s: s.mean() / s.std() * len(s) ** .5
print(f"\nXND trades {len(x)} (contracts mean {x.nx.mean():.1f}), collateral mean ${x.coll.mean():,.0f}; P&L over T-bills: "
      f"total ${x.pnl.sum():,.0f}, mean ${x.pnl.mean():,.0f}/trade t {t(x.pnl):.2f}; per-trade return on collateral "
      f"{x.ret.mean() * 100:.2f}% (worst {x.ret.min() * 100:.1f}%)")
print("by year P&L $:", x.groupby(x.f.dt.year).pnl.sum().round(0).to_dict())
r5 = x.dropna(subset=["pnl_real"]) if "pnl_real" in x else x.iloc[:0]
if len(r5):
    print(f"2025 real XND quotes: {len(r5)} trades, P&L ${r5.pnl_real.sum():,.0f} vs QQQ-scaled proxy ${r5.pnl.sum():,.0f}; "
          f"median bid/ask spread as % of mid XND {r5.spr_x.median() * 100:.0f}% vs QQQ {r5.spr_q.median() * 100:.0f}%")
mark = pd.Series(0.0, sess)
for r in x.itertuples():                                            # realized on the expiry close (fixed-balance overlay)
    mark[r.exp_s:] += r.pnl
base = eq.reindex(sess).dropna()
for name, e in (("final wheel", base), ("wheel + XND leftover", base + mark.reindex(base.index))):
    s = stats(e)
    print(f"{name}: CAGR {s['cagr'] * 100:.2f} Sharpe {s['sharpe']:.2f} max DD {s['max_dd'] * 100:.2f} "
          f"(2020-22 {s['cagr 2020-22'] * 100:.2f}, 2023+ {s['cagr 2023+'] * 100:.2f})")

# (2) hedges
print("\nPut-spread hedge, long at short-strike moneyness - a, short 5% lower; payoff per $ premium, share of QQQ loss offset")
for a in (0.0, 0.02):
    hs = []
    for e in ent.itertuples():
        row = dict(f=e.f, qloss=e.qloss, spx=e.spx)
        for tk, S in (('QQQ', Q), ('XSP', P)):
            k1 = e.m * (1 - a) * S[e.f]; l = leg(tk, e.f, e.exp, k1); s = leg(tk, e.f, e.exp, k1 * 0.95, 0.015)
            if l is None or s is None or s.strike >= l.strike:
                row[tk] = None; continue
            c = e.n * e.k / S[e.f]                                  # contracts for the QQQ put's notional
            row[tk + "_prem"] = c * 100 * (l.ask - s.bid) + FEE * 2 * np.ceil(c)
            row[tk + "_mid"] = c * 100 * ((l.ask + l.bid) - (s.ask + s.bid)) / 2
            row[tk + "_pay"] = c * 100 * (max(l.strike - S[e.exp_s], 0) - max(s.strike - S[e.exp_s], 0))
        hs.append(row)
    h = pd.DataFrame(hs).dropna(subset=["QQQ_prem", "XSP_prem"])
    itm = h[h.qloss > 0]
    for tk in ("QQQ", "XSP"):
        print(f"  a={a:.2f} {tk}: n {len(h)}, premium ${h[tk + '_prem'].sum():,.0f} (${h[tk + '_prem'].mean():,.0f}/put), "
              f"(at mid ${h[tk + '_mid'].sum():,.0f}), payoff ${h[tk + '_pay'].sum():,.0f} -> {h[tk + '_pay'].sum() / h[tk + '_prem'].sum():.2f} per $; "
              f"on {len(itm)} ITM puts offsets {itm[tk + '_pay'].sum() / itm.qloss.sum() * 100:.0f}% of ${itm.qloss.sum():,.0f} "
              f"loss = {itm[tk + '_pay'].sum() / h[tk + '_prem'].sum():.2f} loss offset per $ premium; "
              f"SPX >= 2% down {itm[itm.spx <= -0.02][tk + '_pay'].sum() / itm[itm.spx <= -0.02].qloss.sum() * 100:.0f}%, "
              f"else {itm[itm.spx > -0.02][tk + '_pay'].sum() / max(itm[itm.spx > -0.02].qloss.sum(), 1) * 100:.0f}%")

# (3) one 35-45-day protective put reused across weekly sales vs a new same-expiry wing each week. Both: n puts at
# 0.95 x the short strike, long at the ask. Long hedge: bought on a put sale when none is held (expiry nearest 40 days
# within 35-45), sold at its bid when the short put is assigned or when it would expire before the next short put;
# the weekly wing settles at intrinsic on the short put's expiry.
print("\nput sales per non-overlapping 4-week window starting on a sale:", end=" ")
w, i = [], 0
while i < len(ent):
    j = ent.f.searchsorted(ent.f.iloc[i] + pd.Timedelta(days=28)); w.append(j - i); i = j
w = pd.Series(w); print(f"{len(w)} windows, >= 2 sales in {(w >= 2).sum()}, median {w.median():.0f}")

def far(d, k):
    g = chain('QQQ', d)
    if g is None:
        return None
    dte = (g.expiration - d).dt.days
    g = g[dte.between(35, 45) & (g.ask > 0)]
    if g.empty:
        return None
    g = g[g.expiration == g.expiration.iloc[(dte[g.index] - 40).abs().argmin()]]
    r = g.iloc[(g.strike - k).abs().argmin()]
    return r if abs(r.strike / k - 1) <= 0.01 else None

def bid(d, h):
    if d > h["exp"]:                                                # lapsed before this sale: intrinsic at its expiry close
        return max(h["k"] - Q[sess[np.searchsorted(sess, h["exp"], side="right") - 1]], 0)
    g = chain('QQQ', d)
    r = g[(g.expiration == h["exp"]) & (g.strike == h["k"])] if g is not None else g
    return r.bid.iloc[0] if r is not None and len(r) else max(h["k"] - Q[d], 0)

wk = dict(cost=0.0, pay=0.0, itm=0.0, n=0); lg = dict(cost=0.0, pay=0.0, itm=0.0, n=0, buys=0)
h, flow = None, []                                                  # flow: (date, hedge, net $) by year
for e in ent.itertuples():
    l = leg('QQQ', e.f, e.exp, 0.95 * e.k, 0.015)
    if l is not None:
        wk["cost"] += e.n * 100 * l.ask + FEE * e.n; pw = e.n * 100 * max(l.strike - Q[e.exp_s], 0)
        flow += [(e.f, "wing", -e.n * 100 * l.ask - FEE * e.n), (e.exp_s, "wing", pw)]   # payoff on the expiry close
        wk["pay"] += pw; wk["n"] += 1; wk["itm"] += pw if e.qloss > 0 else 0
    if h is not None and h["exp"] < e.exp:                          # would lapse before this short put: sell it now
        v = h["n"] * 100 * bid(e.f, h) - FEE * h["n"]; lg["pay"] += v; flow += [(e.f, "long", v)]; h = None
    if h is None:
        r = far(e.f, 0.95 * e.k)
        if r is not None:
            h = dict(k=r.strike, exp=r.expiration, n=e.n); lg["cost"] += e.n * 100 * r.ask + FEE * e.n; lg["buys"] += 1
            flow += [(e.f, "long", -e.n * 100 * r.ask - FEE * e.n)]
    if h is not None:
        lg["n"] += 1
        if e.qloss > 0:                                             # assigned: sell the hedge at that close
            v = h["n"] * 100 * bid(e.exp_s, h) - FEE * h["n"]; lg["pay"] += v; lg["itm"] += v; flow += [(e.exp_s, "long", v)]; h = None
qi = ent[ent.qloss > 0].qloss.sum()
for name, s in (("weekly wing", wk), ("35-45d reused", lg)):
    print(f"  {name}: covers {s['n']} sales{', bought ' + str(s['buys']) + 'x' if 'buys' in s else ''}; premium "
          f"${s['cost']:,.0f} (${s['cost'] / s['n']:,.0f}/sale), recovered ${s['pay']:,.0f}, net cost ${s['cost'] - s['pay']:,.0f} "
          f"(${(s['cost'] - s['pay']) / s['n']:,.0f}/sale); recovered on assignments ${s['itm']:,.0f} = {s['itm'] / qi * 100:.0f}% of the "
          f"${qi:,.0f} assignment loss")

fl = pd.DataFrame(flow, columns=["d", "h", "v"])
print("  net hedge $ by year (+ = gain):", fl.groupby([fl.d.dt.year, "h"]).v.sum().unstack().round(0).to_dict())
for k, g in fl.groupby("h"):                                        # realized cash flows on the wheel (fixed-balance overlay)
    s = stats(base + g.groupby("d").v.sum().reindex(base.index, fill_value=0).cumsum())
    print(f"  wheel + {k}: CAGR {s['cagr'] * 100:.2f} Sharpe {s['sharpe']:.2f} max DD {s['max_dd'] * 100:.2f} "
          f"(2020-22 {s['cagr 2020-22'] * 100:.2f}, 2023+ {s['cagr 2023+'] * 100:.2f})")

# (4) QQQ vs XND for the same put exposure (2025, the only cached XND year): XND contracts = n x QQQ strike / XND
# strike (rounded), credits at the bid after fees; XND switch only if its credit beats QQQ's by the cost of buying the
# assigned shares (commission $0.005/share + half a cent spread), P&L to expiry at intrinsic.
rows = []
for e in ent[ent.f.dt.year == 2025].itertuples():
    q = leg('QQQ', e.f, e.exp, e.k); z = leg('XND', e.f, e.exp, e.m * X[e.f], 0.01)
    if q is None or z is None or z.bid <= 0:
        continue
    nx = round(e.n * e.k / z.strike)
    cq, cx = e.n * 100 * q.bid - FEE * e.n, nx * 100 * z.bid - FEE * nx
    rows.append(dict(cq=cq, cx=cx, pq=cq - e.qloss, px=cx - nx * 100 * max(z.strike - X[e.exp_s], 0),
                     use=cx - cq > e.n * 100 * 0.01, sq=(q.ask - q.bid) / q.ask, sx=(z.ask - z.bid) / z.ask))
c = pd.DataFrame(rows)
print(f"\nQQQ vs XND 2025: {len(c)} of {(ent.f.dt.year == 2025).sum()} sales with an XND quote at the same expiry; credit "
      f"QQQ ${c.cq.sum():,.0f} vs XND ${c.cx.sum():,.0f}; XND higher on {(c.cx > c.cq).sum()}, by the switch margin on "
      f"{c.use.sum()}; median spread / ask QQQ {c.sq.median() * 100:.0f}% XND {c.sx.median() * 100:.0f}%; P&L to expiry "
      f"QQQ-only ${c.pq.sum():,.0f}, switch rule ${np.where(c.use, c.px, c.pq).sum():,.0f}")

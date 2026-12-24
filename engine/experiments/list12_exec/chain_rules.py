"""List 12 #3, #4, #6, #7, #8, #9 on the QQQ 15:50 chains (chain_1550, 2020-2026), settled on the raw close at expiry.
Packages (one contract per leg, per-share prices x 100 = dollars):
  wheel put      0.20 |delta| put, expiry closest to 7 DTE, spread <= 10% of mid, held to expiry (every day)
  credit spread  same short + 0.10 |delta| put bought, held to expiry (every day)
  double cal     0.15 |delta| put and call, 7 DTE short, same strikes ~30 DTE long, longs closed at the short expiry (every 5th day)
  2/8 put spread buy ~2% OTM put, sell ~8% OTM put, expiry closest to 30 DTE, held to expiry (every 21st day)
#3 fees: no broker statement in the repo; $0.65 (the backtest rate) vs $1.00 per contract (a stand-in for exchange, ORF and
   OCC on top) per order type, and the share of wheel puts below a minimum net credit.
#4 one adverse tick ($0.01) on the widest leg = $1 per package; slippage absorbable = package P&L at mid / $1.
#6 failed roll: a wheel put whose 15:50 spot is below its sale-day spot while its ask is below the premium is bought back the
   next session; when the new put misses, retry next session (0.20 put sold at the bid, closed at the ask on the original
   expiry) vs wait for the next original signal (flat until the original expiry). Every sale day starts a put (overlapping).
#7 monthly debit put spread, long ~2% OTM, short 5 / 8 / 11 / 15% OTM, ~30 DTE, $2,000 debit budget at the natural (same max
   loss), whole contracts, $0.65 per contract, closed at the natural 5 sessions before expiry vs held to settlement.
#8 two feeds: only ThetaData option quotes on disk; same-vendor check of chain_1550 vs the chain5m 15:50 snapshot.
#9 zero-bid long wings: OTM puts with bid 0 and ask > 0, 1-30 DTE: what they pay at expiry vs the ask; and how often the
   credit spread's long wing is zero-bid on a later day of its life."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
from _l12 import chain1550, settle_px, split, wheel_puts, OUT, C, FEE

c = chain1550()
px = settle_px()
D = np.array(sorted(c.date.unique()))
Spot = c.groupby("date").S.first()
Q = c.set_index(["date", "expiration", "strike", "right"]).sort_index()
Q = Q[~Q.index.duplicated()]
F = lambda d: d.to_string(float_format=lambda v: f"{v:.3f}")
out = [__doc__]


def q(d, e, k, r):
    try:
        return Q.loc[(d, e, k, r)]
    except KeyError:
        return None


def nxt(d, n=1):
    i = np.searchsorted(D, d) + n
    return D[i] if i < len(D) else None


def nearest(x, col, v):
    return x.loc[(x[col] - v).abs().idxmin()] if len(x) else None


c["dte"] = (c.expiration - c.date).dt.days
ok = c[(c.bid > 0) & (c.ask > c.bid) & c.d_mid.notna()]
ok = ok.assign(ad=ok.d_mid.abs())

# packages
W = wheel_puts(c)
W = W[W.expiration.isin(px.index)]
rows = {"wheel put": [], "credit spread": [], "double cal": [], "2/8 put spread": []}
for d, w in W.iterrows():
    x = ok[(ok.date == d) & (ok.expiration == w.expiration) & (ok.right == "P") & (ok.strike < w.strike)]
    Sx = px[w.expiration]
    rows["wheel put"].append(dict(date=d, pnl=100 * (w.mid - max(w.strike - Sx, 0)), credit=100 * w.bid, legs=1, legs_close=0,
                                  wide=w.ask - w.bid, nat=100 * (w.ask - w.bid) / 2))
    l = nearest(x, "ad", 0.10)
    if l is not None:
        rows["credit spread"].append(dict(date=d, pnl=100 * (w.mid - l.mid - max(w.strike - Sx, 0) + max(l.strike - Sx, 0)),
                                          credit=100 * (w.bid - l.ask), legs=2, legs_close=0,
                                          wide=max(w.ask - w.bid, l.ask - l.bid),
                                          nat=100 * ((w.ask - w.bid) + (l.ask - l.bid)) / 2))
for d in D[::5]:
    x = ok[ok.date == d]
    s = x[x.dte.between(3, 12)]
    if s.empty:
        continue
    es = s.expiration.iloc[(s.dte - 7).abs().argmin()]
    lg = x[x.dte.between(23, 40)]
    if lg.empty or es not in px.index:
        continue
    el = lg.expiration.iloc[(lg.dte - 30).abs().argmin()]
    pnl, cr, wide, nat, good = 0.0, 0.0, 0.0, 0.0, True
    for r in ("P", "C"):
        sh = nearest(s[(s.expiration == es) & (s.right == r)], "ad", 0.15)
        lo = None if sh is None else q(d, el, sh.strike, r)
        lc = None if sh is None else q(es, el, sh.strike, r)                 # long leg at the short expiry
        if lo is None or lc is None or not lo.bid > 0 or not lc.ask > 0:
            good = False; break
        intr = max(sh.strike - px[es], 0) if r == "P" else max(px[es] - sh.strike, 0)
        pnl += 100 * (lc.mid - lo.mid + sh.mid - intr)
        cr += 100 * (lo.ask - sh.bid)
        wide = max(wide, lo.ask - lo.bid, sh.ask - sh.bid, lc.ask - lc.bid)
        nat += 100 * ((lo.ask - lo.bid) + (sh.ask - sh.bid) + (lc.ask - lc.bid)) / 2
    if good:
        rows["double cal"].append(dict(date=d, pnl=pnl, credit=-cr, legs=4, legs_close=2, wide=wide, nat=nat))
SP = []
for d in D[::21]:
    x = ok[(ok.date == d) & (ok.right == "P") & ok.dte.between(20, 45)]
    if x.empty:
        continue
    e = x.expiration.iloc[(x.dte - 30).abs().argmin()]
    x = x[x.expiration == e]
    if e not in px.index:
        continue
    S, Sx = Spot[d], px[e]
    lg = x.loc[(x.strike - 0.98 * S).abs().idxmin()]
    sh = x.loc[(x.strike - 0.92 * S).abs().idxmin()]
    rows["2/8 put spread"].append(dict(date=d, pnl=100 * (max(lg.strike - Sx, 0) - max(sh.strike - Sx, 0) - lg.mid + sh.mid),
                                       credit=-100 * (lg.ask - sh.bid), legs=2, legs_close=0,
                                       wide=max(lg.ask - lg.bid, sh.ask - sh.bid), nat=100 * ((lg.ask - lg.bid) + (sh.ask - sh.bid)) / 2))
    # 7: same long, several short widths, equal debit budget
    p5 = x.loc[x.strike.sub(0.98 * S).abs().idxmin()]
    cl = q(D[max(np.searchsorted(D, e) - 5, 0)], e, None, "P") if False else None
    dc = D[max(np.searchsorted(D, e) - 5, 0)]
    for wd in (0.05, 0.08, 0.11, 0.15):
        s2 = x.loc[(x.strike - (1 - wd) * S).abs().idxmin()]
        debit = p5.ask - s2.bid
        if debit <= 0 or s2.strike >= p5.strike:
            continue
        n = int(2000 // (100 * debit))
        if n == 0:
            continue
        a, b = q(dc, e, p5.strike, "P"), q(dc, e, s2.strike, "P")
        close = (a.bid - b.ask) if a is not None and b is not None else np.nan
        settle = max(p5.strike - Sx, 0) - max(s2.strike - Sx, 0)
        SP.append(dict(date=d, width=wd, n=n, debit=100 * n * debit, fee_open=2 * n * FEE,
                       pnl_settle=100 * n * (settle - debit) - 2 * n * FEE,
                       pnl_close=100 * n * (close - debit) - 4 * n * FEE, close_cost=100 * n * ((a.mid - b.mid) - close) if a is not None and b is not None else np.nan,
                       ret=Sx / S - 1, maxpay=100 * n * (p5.strike - s2.strike)))

out.append("\n#4 package P&L at mid, $ per package (no fees), and $1 ticks absorbable:")
P = {}
for k, v in rows.items():
    d = pd.DataFrame(v)
    P[k] = d
    t = split(d, "pnl")
    out += [f"\n{k}: legs {d.legs.iloc[0]} (+{d.legs_close.iloc[0]} closed), widest leg spread median ${d.wide.median():.2f}, "
            f"half-spread on all legs at entry median ${d.nat.median():.1f} per package",
            F(t), f"ticks absorbable (P&L at mid / $1): IS median {t.loc['IS', 'q50']:.1f} mean {t.loc['IS', 'mean']:.1f}; "
            f"OOS median {t.loc['OOS', 'q50']:.1f} mean {t.loc['OOS', 'mean']:.1f}"]

out.append("\n#3 fees per package (contracts x legs, opening + closing orders), share of |net credit or debit| at the natural:")
for k, d in P.items():
    m = d.legs.iloc[0] + d.legs_close.iloc[0]
    cr = d.credit.abs()
    out.append(f"{k}: {m} contract fills; fee $0.65 = ${m * 0.65:.2f} ({100 * (m * 0.65 / cr).median():.1f}% of median |net|, "
               f"{100 * (m * 0.65 / d.pnl.mean()):.0f}% of mean P&L), $1.00 = ${m:.2f} ({100 * (m / cr).median():.1f}%)")
w = P["wheel put"]
out.append("+roll = 2 orders (buy back + sell new): $1.30 at $0.65, $2.00 at $1.00 per contract rolled.")
for th in (10, 15, 20, 30):
    s = w[w.credit < th]
    out.append(f"wheel puts with credit below ${th}: {100 * len(s) / len(w):.1f}% (IS {100 * (s.date <= '2023-12-31').sum() / (w.date <= '2023-12-31').sum():.1f}%, "
               f"OOS {100 * (s.date > '2023-12-31').sum() / (w.date > '2023-12-31').sum():.1f}%); their P&L at mid:\n{F(split(s, 'pnl'))}")
out.append("wheel puts with credit >= $20:\n" + F(split(w[w.credit >= 20], "pnl")))

# 6 failed roll
R = []
for d, w0 in W.iterrows():
    e, K, prem, S0 = w0.expiration, w0.strike, w0.bid, Spot[d]
    t = nxt(d)
    while t is not None and t < e:
        o = q(t, e, K, "P")
        if o is not None and Spot[t] < S0 and o.ask < prem:
            break
        t = nxt(t)
    if t is None or t >= e:
        continue
    t2 = nxt(t, 2)                                   # buyback on t+1, new put missed, retry on t+2
    if t2 is None or t2 >= e:
        continue
    x = ok[(ok.date == t2) & (ok.right == "P") & ok.dte.between(3, 12) & ((ok.ask - ok.bid) <= 0.10 * ok.mid)]
    if x.empty:
        continue
    ee = x.expiration.iloc[(x.dte - 7).abs().argmin()]
    n = nearest(x[x.expiration == ee], "ad", 0.20)
    m = q(e, ee, n.strike, "P") if ee > e else None
    close = m.ask if m is not None else (max(n.strike - px[e], 0) if ee == e else np.nan)
    if np.isnan(close):
        continue
    R.append(dict(date=d, trig=t, retry=100 * (n.bid - close) - 2 * FEE, retry_mid=100 * (n.mid - (m.mid if m is not None else close)),
                  ret=px[e] / Spot[t2] - 1))
R = pd.DataFrame(R)
out += [f"\n#6 failed-roll events (overlapping sale days) {len(R)} of {len(W)} wheel puts trigger with >= 2 sessions left",
        "retry next session minus wait (flat), $ per contract, sold at bid, closed at ask on the original expiry, fees in:", F(split(R, "retry")),
        "same at mid, no fees:", F(split(R, "retry_mid")),
        "retry on QQQ down legs (QQQ return retry day to original expiry < -1%):", F(split(R[R.ret < -0.01], "retry"))]

# 7 widths
SP = pd.DataFrame(SP)
out.append(f"\n#7 debit put spread long ~2% OTM, $2,000 budget, {SP.date.nunique()} months:")
for wd, d in SP.groupby("width"):
    out += [f"\nshort {wd:.0%} OTM: contracts median {d.n.median():.0f}, debit used median ${d.debit.median():.0f}, "
            f"opening fees median ${d.fee_open.median():.1f}, max payoff median ${d.maxpay.median():.0f}, "
            f"closing cost vs mid 5 sessions out median ${d.close_cost.median():.0f}",
            "held to settlement:", F(split(d, "pnl_settle")), "closed at natural 5 sessions before expiry:", F(split(d, "pnl_close")),
            "months QQQ fell > 5% (settlement):", F(split(d[d.ret < -0.05], "pnl_settle"))]

# 8 same-vendor check
M = []
for f in glob.glob(f"{C}/chain5m/QQQ/*.parquet")[::15]:
    z = pd.read_parquet(f)
    if not hasattr(z.timestamp, "dt") or os.path.basename(f).count("_") > 1:
        continue
    z = z[z.timestamp.dt.strftime("%H:%M") == "15:50"]
    if z.empty:
        continue
    z = z.assign(date=z.timestamp.dt.tz_localize(None).dt.normalize(), expiration=pd.to_datetime(z.expiration))
    j = z.merge(c[["date", "expiration", "strike", "right", "bid", "ask"]], on=["date", "expiration", "strike", "right"], suffixes=("", "_c"))
    if len(j):
        M.append(j)
M = pd.concat(M)
same = (M.bid == M.bid_c) & (M.ask == M.ask_c)
dm = ((M.bid + M.ask) - (M.bid_c + M.ask_c)).abs() / 2
out += [f"\n#8 chain_1550 vs chain5m 15:50 snapshot (every 15th file): {len(M)} quotes, identical bid and ask {100 * same.mean():.1f}%, "
        f"|mid diff| > $0.05 on {100 * (dm > 0.05).mean():.2f}%, crossed or zero-ask in either {100 * ((M.ask < M.bid) | (M.ask_c < M.bid_c) | (M.ask_c <= 0)).mean():.2f}%"]

# 9 zero-bid wings
z = c[(c.right == "P") & (c.bid == 0) & (c.ask > 0) & (c.strike < c.S) & c.dte.between(1, 30) & c.expiration.isin(px.index)].copy()
z["pay"] = 100 * np.maximum(z.strike - z.expiration.map(px), 0)
z["keep"] = z.pay - 100 * 0.0                                       # closing a zero-bid long gets $0
out += [f"\n#9 zero-bid OTM puts 1-30 DTE: {len(z)} quotes on {z.date.nunique()} days, median ask ${100 * z.ask.median():.0f}, "
        f"median distance OTM {100 * (1 - z.strike / z.S).median():.1f}%; pay anything at expiry {100 * (z.pay > 0).mean():.2f}%",
        "keep (settlement value, $ per contract) vs close for $0, per quote:", F(split(z, "keep")),
        f"mean payoff ${z.pay.mean():.2f} vs mean ask ${100 * z.ask.mean():.2f} vs fee saved by not closing ${FEE:.2f}"]
cs = P["credit spread"]
hit = 0
for d, w0 in W.iterrows():
    x = ok[(ok.date == d) & (ok.expiration == w0.expiration) & (ok.right == "P") & (ok.strike < w0.strike)]
    l = nearest(x, "ad", 0.10)
    if l is None:
        continue
    life = c[(c.expiration == w0.expiration) & (c.strike == l.strike) & (c.right == "P") & (c.date > d) & (c.date < w0.expiration)]
    hit += bool((life.bid == 0).any())
out.append(f"credit spread long wing zero-bid on some later day before expiry: {100 * hit / len(cs):.1f}% of {len(cs)} spreads")
txt = "\n".join(out); print(txt)
open(f"{OUT}/chain_rules.txt", "w").write(txt)

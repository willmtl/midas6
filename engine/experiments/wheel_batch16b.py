"""2026-12-16 list of 10 + MNQ skew, per-signal studies on the final QQQ wheel's put sales and on the standalone weekly
put-write's (wheel_batch16_common); IS <= 2023, OOS 2024+:
  2  implied miss size: realized put return / strike of the smallest- vs largest-miss candidate (digital 0.17-0.25, 4-10
     DTE) on the same day (every 5th session)
  3  standalone covered-call book (shares held, a 7d call every expiry): upside budget at +10% vs fixed fraction
  4  bull put spreads (0.20 / 0.10 delta, 7d, OIC) ending between the strikes: closing both legs at the expiry close
     (short ask - long bid) vs assignment and selling the shares at the next open / close
  5  buy limit at the put's strike, live through expiry (fills at min(open, K) on the first session whose low <= K,
     marked at the expiry close) vs the put credit
  6  call at the put's strike and expiry (ask), sized to the put's starting dollar delta, vs the put (OIC long calls)
  7  standalone collar (shares + 30d 0.25-delta put bought + 30d 0.25-delta call sold): legs to expiry vs one net exit
     target (S - call ask + put bid >= (1 + tgt) x entry cost), re-entered at that close
  9  QQQ put (7d, 0.20 delta at the prior close) at 09:35 vs 10:05 on VIX settlement Wednesdays vs other Wednesdays:
     bid change net of delta x spot move, mid-IV change, spread (5-minute NBBO, cached days only)
 11  MNQ overnight skew: no CME futures-option data (ThetaData / Polygon have none); proxy = QQQ 25-delta put - call IV
     at 09:35 minus the prior close's, same expiry as the put sold that day; does it predict that put's loss after the
     overnight gap and 09:35 ATM IV?
  deck-stack exec backend -- python -m engine.experiments.wheel_batch16b"""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import pick
from engine.experiments.wheel import stats
from engine.experiments.wheel_batch16_common import (bt, t, sess, S, O, LO, IS, OOS, run, alone, sales, exp_session, nxt,
                                                     tstat, ols, YRS, miss_table, okspread, budget, frac)

e0, log0 = run(); a0, la0 = alone()
W, A = sales(log0, e0), sales(la0, a0)
W, A = W[W.x <= sess[-1]], A[A.x <= sess[-1]]
half = lambda s, idx: f"IS {s[idx <= '2023-12-31'].mean():+.4f} OOS {s[idx > '2023-12-31'].mean():+.4f}"
book = lambda r, per: (lambda e: f"CAGR {(e.iloc[-1] ** (1 / YRS) - 1) * 100:6.2f} Sharpe {r.mean() / r.std() * per ** .5:.2f} "
                                f"DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.2f}")((1 + r).cumprod())
rate = lambda f, x: bt.rate.get(f, 0) * (x - f).days / 365

# ---------------------------------------------------------------- 2
print("=== 2 implied miss size: same-day small- vs large-miss candidate, realized (credit - intrinsic) / strike")
rec = []
for f in sess[:-10][::5]:
    s = t.surface(f, "P", bt.rate[f]); g = miss_table(s) if s is not None else []
    if len(g) < 2:
        continue
    g = g.assign(x=[exp_session(x) for x in g.expiration]); g = g[g.x <= sess[-1]]
    if len(g) < 2:
        continue
    r = (g.bid - np.maximum(g.strike - S[g.x].to_numpy(), 0)) / g.strike
    rec.append(dict(f=f, small=r[g.mk.idxmin()], big=r[g.mk.idxmax()], mk_s=g.mk.min(), mk_b=g.mk.max(), dte_s=g.dte[g.mk.idxmin()],
                    dte_b=g.dte[g.mk.idxmax()], corr=np.corrcoef(g.mk, r)[0, 1] if len(g) > 3 and r.std() > 0 else np.nan))
r = pd.DataFrame(rec).set_index("f"); dd = r.small - r.big
print(f"  days {len(r)}; miss/K small {r.mk_s.mean():.4f} (dte {r.dte_s.mean():.1f}) big {r.mk_b.mean():.4f} (dte {r.dte_b.mean():.1f})")
print(f"  return/strike small {r.small.mean():+.5f} big {r.big.mean():+.5f}; small - big {dd.mean():+.5f} t {tstat(dd):.2f} ({half(dd, dd.index)}); "
      f"mean within-day corr(miss, return) {r['corr'].mean():+.3f} t {tstat(r['corr']):.2f}")

# ---------------------------------------------------------------- 3
print("\n=== 3 standalone covered-call book (1,000 shares, a 7d call each expiry, entry at the expiry close)")
for lab, ch in [(f"budget {b:.0%}", budget(b)) for b in (0.01, 0.02, 0.03, 0.05)] + [(f"fixed {x:.0%}", frac(x)) for x in (0.25, 0.5, 0.75, 1.0)] + [("buy-hold", None)]:
    f, rs, idx = sess[0], [], []
    while True:
        s = t.surface(f, "C", bt.rate[f]); c = ch(f, "C", s, 1000, 0) if ch and s is not None else None
        x = exp_session(c[0].expiration) if c is not None and c[1] else sess[min(sess.get_loc(f) + 5, len(sess) - 1)]
        if x <= f or x >= sess[-1]:
            break
        opt = (c[0].bid - max(S[x] - c[0].strike, 0)) * 100 * c[1] if c is not None and c[1] else 0
        rs.append(S[x] / S[f] - 1 + opt / (1000 * S[f])); idx.append(x); f = x
    rs = pd.Series(rs, idx); print(f"  {lab:14s} {book(rs, len(rs) / YRS)} | {half(rs, rs.index)} per period, n {len(rs)}")

# ---------------------------------------------------------------- 4
print("\n=== 4 bull put spreads ending between strikes: close both at the expiry close vs assignment")
for sd, ld in ((0.20, 0.10), (0.30, 0.15)):
    seen, ev = set(), []
    for f in sess[:-6]:
        s = t.surface(f, "P", bt.rate[f])
        a = pick(s, sd, 7, (sd - 0.1, sd + 0.1), bt.cfg.costs)
        if a is None or a.expiration in seen:
            continue
        g = okspread(s[(s.expiration == a.expiration) & (s.strike < a.strike)])
        if not len(g):
            continue
        b = g.iloc[(g.delta.abs() - ld).abs().argmin()]; seen.add(a.expiration); x = exp_session(a.expiration); x1 = nxt(x)
        if x1 is None or not (b.strike < S[x] < a.strike):
            continue
        qa, qb = t.quote(x, "P", a.strike, a.expiration), t.quote(x, "P", b.strike, b.expiration)
        if not qa:
            continue
        close = qa[1] - (qb[0] if qb else 0)                  # $/sh paid to close both legs
        ev.append(dict(x=x, close=close, intr=a.strike - S[x], open_=a.strike - O[x1], close_=a.strike - S[x1]))
    ev = pd.DataFrame(ev).set_index("x")
    if len(ev):
        c1, c2 = ev.close - ev.open_, ev.close - ev.close_
        print(f"  {sd:.2f}/{ld:.2f}: {len(ev)} expiries between strikes; close-both cost over intrinsic {(ev.close - ev.intr).mean():+.3f} $/sh; "
              f"vs assign + sell next open: {c1.mean():+.3f} $/sh t {tstat(c1):.2f} (sd {ev.open_.std():.2f}), next close {c2.mean():+.3f} t {tstat(c2):.2f}; "
              f"worst overnight {(ev.intr - ev.open_).min():+.2f} $/sh")

# ---------------------------------------------------------------- 5, 6
for name, D in (("wheel", W), ("standalone", A)):
    rec = []
    for r in D.itertuples():
        hold = sess[(sess > r.f) & (sess <= r.x)]
        hit = hold[LO[hold].to_numpy() <= r.K]
        lim = S[r.x] - min(O[hit[0]], r.K) if len(hit) else 0.0
        put = r.bid - max(r.K - S[r.x], 0)
        sc, sp = t.surface(r.f, "C", bt.rate[r.f]), t.surface(r.f, "P", bt.rate[r.f])
        mc = sc[(sc.strike == r.K) & (sc.expiration == r.exp)] if sc is not None else []
        mp = sp[(sp.strike == r.K) & (sp.expiration == r.exp)] if sp is not None else []
        call = (max(S[r.x] - r.K, 0) - mc.ask.iloc[0]) * abs(mp.delta.iloc[0]) / mc.delta.iloc[0] if len(mc) and len(mp) else np.nan
        rec.append(dict(f=r.f, x=r.x, n=r.n, K=r.K, put=put / r.K, lim=lim / r.K, call=call / r.K, touch=len(hit) > 0,
                        itm=S[r.x] < r.K, rf=rate(r.f, r.x)))
    R = pd.DataFrame(rec).set_index("f"); d5, d6 = R.lim - R.put, R.call - R.put
    print(f"\n=== 5 {name}: buy limit at the strike vs the put, per signal / strike (n {len(R)}, touched {R.touch.mean():.0%}, ITM at expiry {R.itm.mean():.0%})")
    print(f"  put {R.put.mean():+.5f}, limit {R.lim.mean():+.5f}, limit - put {d5.mean():+.5f} t {tstat(d5):.2f} ({half(d5, d5.index)}); "
          f"touched-then-recovered {((R.touch) & (~R.itm)).mean():.0%}: limit - put there {d5[R.touch & ~R.itm].mean():+.5f}")
    print(f"  weekly books (collateral = strike, + T-bills): put {book(R.put + R.rf, len(R) / YRS)} | limit {book(R.lim + R.rf, len(R) / YRS)}")
    if name == "wheel":
        print(f"  wheel $: limit - put {(d5 * R.K * 100 * R.n).sum() / YRS:+,.0f}/yr on ${e0.mean():,.0f} mean equity (puts held to expiry, +roll ignored)")
    c = R.dropna(subset=["call"]); d6 = c.call - c.put
    print(f"=== 6 {name}: call at the put strike, same dollar delta (n {len(c)})")
    print(f"  put {c.put.mean():+.5f}, call {c.call.mean():+.5f}, call - put {d6.mean():+.5f} t {tstat(d6):.2f} ({half(d6, d6.index)}); "
          f"call book {book(c.call + c.rf, len(c) / YRS)} | put book {book(c.put + c.rf, len(c) / YRS)}")
    if name == "wheel":
        print(f"  wheel $: call - put {(d6 * c.K * 100 * c.n).sum() / YRS:+,.0f}/yr")

# ---------------------------------------------------------------- 7
print("\n=== 7 standalone collar: legs to expiry vs one net exit target")


def collar(tgt):
    eq, v0, pos, out = 1.0, None, None, {}
    for i, d in enumerate(sess):
        if pos:
            qc, qp = t.quote(d, "C", pos["kc"], pos["exp"]), t.quote(d, "P", pos["kp"], pos["exp"])
            V = S[d] - (qc[1] if qc else max(S[d] - pos["kc"], 0)) + (qp[0] if qp else max(pos["kp"] - S[d], 0))
            if d >= pos["x"]:
                V = S[d] - max(S[d] - pos["kc"], 0) + max(pos["kp"] - S[d], 0)
            out[d] = eq * V / pos["c0"]
            if d >= pos["x"] or (tgt and V >= pos["c0"] * (1 + tgt)):
                eq, pos = out[d], None
        else:
            out[d] = eq
        if pos is None and i + 1 < len(sess):
            sp, sc = t.surface(d, "P", bt.rate[d]), t.surface(d, "C", bt.rate[d])
            p, c = pick(sp, 0.25, 30, (0.15, 0.35), bt.cfg.costs), pick(sc, 0.25, 30, (0.15, 0.35), bt.cfg.costs)
            if p is not None and c is not None and p.expiration == c.expiration:
                pos = dict(kp=p.strike, kc=c.strike, exp=p.expiration, x=exp_session(p.expiration), c0=S[d] + p.ask - c.bid)
                if pos["x"] <= d:
                    pos = None
    return pd.Series(out)


bh = t.ind.adj.reindex(sess)
print(f"  QQQ buy-hold              {stats(bh)['cagr'] * 100:6.2f} / {stats(bh)['sharpe']:.2f} / {stats(bh)['max_dd'] * 100:6.2f}")
for tgt in (None, 0.02, 0.03, 0.05, 0.08):
    e = collar(tgt); s = stats(e)
    print(f"  collar target {tgt!s:5s}       {s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f} | IS {stats(e[IS])['cagr'] * 100:6.2f} OOS {stats(e[OOS])['cagr'] * 100:6.2f}", flush=True)

# ---------------------------------------------------------------- 9, 11: cached 5-minute QQQ chains (one 4-10 DTE expiry a day)
C5 = {}
for p in sorted((data.ROOT / "chain5m" / "QQQ").glob("*.parquet")):
    d, x = (pd.Timestamp(s) for s in p.stem.split("_"))
    if d in sess and 4 <= (x - d).days <= 10 and (d not in C5 or abs((x - d).days - 7) < abs((C5[d][0] - d).days - 7)):
        C5[d] = (x, p)


def at(day, hh, mm):
    """(chain rows, spot) at the first 5-minute mark >= hh:mm: spot = open of the 5-minute bar starting there."""
    x, p = C5[day]; bp = data.ROOT / "bars5m" / "QQQ" / f"{day:%Y-%m-%d}.parquet"
    if not bp.exists():
        return None
    c, b = pd.read_parquet(p).dropna(subset=["bid", "ask"]), pd.read_parquet(bp)
    c = c[(c.bid > 0) & (c.timestamp.dt.time >= pd.Timestamp(f"{hh}:{mm}").time())]
    if not len(c):
        return None
    ts = c.timestamp.min(); c = c[c.timestamp == ts].copy(); b = b[b.index >= ts]
    if not len(b):
        return None
    s = b.open.iloc[0]; T = ((x + pd.Timedelta(hours=16)).tz_localize(ts.tz) - ts).total_seconds() / vol.YEAR_SECONDS
    r = bt.rate.get(day, 0); mid = (c.bid + c.ask) / 2
    c["iv"] = [vol.implied_vol(m, s, k, T, rt, r) for m, k, rt in zip(mid, c.strike, c.right)]
    c["delta"] = [vol.bs_delta(s, k, T, v, rt, r) if v == v else np.nan for k, v, rt in zip(c.strike, c.iv, c.right)]
    return c.dropna(subset=["iv"]), s


def wing_iv(c, right, dl):
    g = c[(c.right == right)]
    return g.iv.iloc[(g.delta.abs() - dl).abs().argmin()] if len(g) else np.nan


def eod_iv(day, x, right, dl):
    s = t.surface(day, right, bt.rate[day]); g = s[s.expiration == x] if s is not None else []
    return g.iv.iloc[(g.delta.abs() - dl).abs().argmin()] if len(g) else np.nan


# VIX settlement: the Wednesday 30 days before the next month's third Friday (session before it if a holiday)
vset = set()
for m in pd.date_range(sess[0] - pd.offsets.MonthBegin(1), sess[-1], freq="MS"):
    nm = m + pd.offsets.MonthBegin(1); fr = nm + pd.offsets.WeekOfMonth(week=2, weekday=4) if nm.weekday() != 4 or nm.day > 7 else nm + pd.Timedelta(days=14)
    fr = pd.date_range(nm, nm + pd.Timedelta(days=27), freq="W-FRI")[2]; w = fr - pd.Timedelta(days=30)
    vset.add(sess[sess <= w][-1] if (sess <= w).any() else w)

print("\n=== 9 QQQ put at 09:35 vs 10:05: VIX settlement Wednesdays vs other Wednesdays (cached days)")
rec = []
for d in [d for d in C5 if d.weekday() == 2 or d in vset]:
    x = C5[d][0]; pv = sess[sess.get_loc(d) - 1] if sess.get_loc(d) else None
    s0 = t.surface(pv, "P", bt.rate[pv]) if pv is not None else None
    g = s0[s0.expiration == x] if s0 is not None else []
    a1, a2 = at(d, 9, 35), at(d, 10, 5)
    if not len(g) or a1 is None or a2 is None:
        continue
    K = g.strike.iloc[(g.delta.abs() - 0.20).abs().argmin()]
    p1, p2 = a1[0][(a1[0].right == "P") & (a1[0].strike == K)], a2[0][(a2[0].right == "P") & (a2[0].strike == K)]
    if not len(p1) or not len(p2):
        continue
    p1, p2 = p1.iloc[0], p2.iloc[0]
    rec.append(dict(d=d, vix=d in vset, adj=(p2.bid - p1.bid - p1.delta * (a2[1] - a1[1])) / K * 1e4, dv=(p2.iv - p1.iv) * 100,
                    sp1=(p1.ask - p1.bid) / ((p1.ask + p1.bid) / 2) * 100, sp2=(p2.ask - p2.bid) / ((p2.ask + p2.bid) / 2) * 100))
R9 = pd.DataFrame(rec)
for k, g in R9.groupby("vix"):
    print(f"  {'VIX settle' if k else 'other Wed':10s} n {len(g):3d}: 10:05 bid - 09:35 bid, delta-adjusted {g.adj.mean():+.2f} bp of strike "
          f"(t {tstat(g.adj):.2f}); mid IV {g.dv.mean():+.2f} pts (t {tstat(g.dv):.2f}); spread {g.sp1.mean():.1f}% -> {g.sp2.mean():.1f}%")
if R9.vix.any():
    v, o = R9[R9.vix], R9[~R9.vix]
    print(f"  settle - other: adj bid {v.adj.mean() - o.adj.mean():+.2f} bp t {(v.adj.mean() - o.adj.mean()) / np.sqrt(v.adj.var() / len(v) + o.adj.var() / len(o)):.2f}; "
          f"IV {v.dv.mean() - o.dv.mean():+.2f} pts t {(v.dv.mean() - o.dv.mean()) / np.sqrt(v.dv.var() / len(v) + o.dv.var() / len(o)):.2f}")
print(f"  final-wheel put sales logged on VIX settlement days: {W.f.isin(vset).sum()} of {len(W)}; next session {W.f.map(nxt).isin(vset).sum()}")

print("\n=== 11 MNQ skew proxy: QQQ 25-delta put - call IV at 09:35 minus the same at the prior close (same expiry)")
rec = []
for d in C5:
    i = sess.get_loc(d)
    if i == 0 or i + 1 >= len(sess):
        continue
    pv, x = sess[i - 1], C5[d][0]; a = at(d, 9, 35)
    sk0 = eod_iv(pv, x, "P", 0.25) - eod_iv(pv, x, "C", 0.25)
    if a is None or sk0 != sk0:
        continue
    sp = t.surface(d, "P", bt.rate[d]); pk = pick(sp, 0.20, 7, (0.1, 0.3), bt.cfg.costs) if sp is not None else None
    if pk is None:
        continue
    xx = exp_session(pk.expiration)
    if xx <= d or xx > sess[-1]:
        continue
    q = t.quote(sess[i + 1], "P", pk.strike, pk.expiration)  # fill at the next session's bid, as the wheel
    if not q:
        continue
    rec.append(dict(d=d, dsk=(wing_iv(a[0], "P", 0.25) - wing_iv(a[0], "C", 0.25) - sk0) * 100, sk0=sk0 * 100,
                    gap=(O[d] / S[pv] - 1) * 100, atm=wing_iv(a[0], "P", 0.5) * 100,
                    y=(q[0] - max(pk.strike - S[xx], 0)) / pk.strike * 1e4))
R = pd.DataFrame(rec).set_index("d").dropna()
print(f"  days {len(R)}; skew change mean {R.dsk.mean():+.2f} pts sd {R.dsk.std():.2f}; corr with gap {R.dsk.corr(R.gap):+.2f}")
for lab, cols in (("skew change only", ["dsk"]), ("+ gap + ATM IV", ["dsk", "gap", "atm"]), ("+ gap + ATM IV + prior skew", ["dsk", "gap", "atm", "sk0"])):
    for per, M in (("all", R), ("IS", R[R.index <= "2023-12-31"]), ("OOS", R[R.index > "2023-12-31"])):
        b, tt = ols(M.y, M[cols])
        print(f"  {lab:28s} {per:3s} n {len(M):4d}: put P&L (bp of strike) on skew change {b[1]:+.2f} t {tt[1]:+.2f}; "
              + ", ".join(f"{c} {bb:+.2f} t {ts:+.2f}" for c, bb, ts in zip(cols[1:], b[2:], tt[2:])))
q80 = R.dsk.expanding(100).quantile(0.8).shift(1)
for qq in (0.8, 0.9):
    thr = R.dsk.expanding(100).quantile(qq).shift(1); top = R.dsk > thr
    print(f"  top {1 - qq:.0%} widening days (expanding): n {top.sum()}, put P&L {R.y[top].mean():+.1f} bp vs rest {R.y[~top & thr.notna()].mean():+.1f} bp")
    gate = pd.Series(False, sess); gate[top[top].index] = True
    from engine.experiments.wheel_batch16_common import row, blk, every
    row(f"wheel skip top {1 - qq:.0%} skew widening", run(puts=blk & ~gate)[0], "", run)
    row(f"standalone skip top {1 - qq:.0%}", alone(puts=every & ~gate)[0], "", alone)

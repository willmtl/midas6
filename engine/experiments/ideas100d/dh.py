"""Shared helpers for global ideas 375-425 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27. exec() this file (not import):
runs ideas100c/bh.py (main weights w0 on the rerun live stack: 60.3 / 2.66 / -12.4, IS 70.5 / 2.93, OOS 48.1 / 2.29) and adds the
n41_52_alloc.py helpers:
  scaled(gm)        {column: g series} -> per-$1 streams scaled by g (10 bp per unit change x activity; BTC legs 30 bp)
  run(lbl, ...)     main weights with modified / extra columns; prints the row, goal test vs baseline EB, diff without its own
                    10 best difference days, top-5 drawdowns; returns the series
  dd_eps(e)         top drawdown episodes
  VG                VIX / VIX3M > 1.05 at the prior close (main strategy's overlay gate), E41 = gated main (overlays x0.5)
  dsum(lbl, e, b)   one-line summary of e vs b (IS / OOS / ex-own-top-10 CAGR and Sharpe deltas, diff without 10 best diff days)"""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
COLS = list(O0.columns); W = dict(zip(COLS, w0))
BL = ['btc sleeve gated', 'btc sleeve', 'btc capitulation']
r_ = lambda t: P.px(t).pct_change().reindex(ix).fillna(0)
USE0 = pd.Series(A0.to_numpy() @ w0, ix)


def scaled(gm):
    Om, Am = {}, {}
    for k, g in gm.items():
        g = g.reindex(ix).fillna(1.).clip(lower=0)
        if k in BL:
            p = B['pos ' + k]; Om[k] = g * B[k] - g * p * bill - g.diff().abs().fillna(0) * p * 3e-3; Am[k] = g * p
        else:
            Om[k] = g * O0[k] - g.diff().abs().fillna(0) * A0[k] * 1e-3; Am[k] = g * A0[k]
    return Om, Am


def dd_eps(e, n=5):
    q = (1 + e + bill).cumprod(); out, used = [], pd.Series(False, ix); dd = q / q.cummax() - 1
    for _ in range(n):
        t = dd[~used].idxmin(); pk = q[:t].idxmax(); rec = q[t:][q[t:] >= q[pk]]
        end = rec.index[0] if len(rec) else ix[-1]; used[(ix >= pk) & (ix <= end)] = True; out.append((pk, t, float(dd[t])))
    return out


def dsum(lbl, e, b=None):
    b = EB if b is None else b
    a, z = stats(e), stats(b); x = e - b
    ok = (a['ci'] > z['ci'] and a['si'] > z['si'] and a['co'] > z['co'] and a['so'] > z['so'] and a['ct'] > z['ct'] and a['st'] > z['st'])
    s = (f"  SUM {lbl:48s} full {a['c']:.1%} / {a['s']:.2f} / {a['dd']:.1%} | IS {100 * (a['ci'] - z['ci']):+.1f} / {a['si'] - z['si']:+.2f} | "
         f"OOS {100 * (a['co'] - z['co']):+.1f} / {a['so'] - z['so']:+.2f} | ex-top10 {100 * (a['ct'] - z['ct']):+.1f} / {a['st'] - z['st']:+.2f} | "
         f"diff sum {x.sum() * 100:+.2f}% w/o 10 best diff days {x.drop(x.nlargest(10).index).sum() * 100:+.2f}% | "
         f"changed days {(x.abs() > 1e-7).sum()} | {'PASS' if ok else 'fail'}")
    print(s)
    return ok


def run(lbl, gm=None, cols=None, wx=(), Om2=None, Am2=None, base=None):
    Om, Am = scaled(gm or {})
    Om.update(Om2 or {}); Am.update(Am2 or {})
    e, _ = ext(lbl, cols or {}, list(wx), refit=False, Omod=Om, Amod=Am)
    print("    top-5 drawdowns " + ", ".join(f"{c:+.1%}" for _, _, c in dd_eps(e)))
    dsum(lbl, e, EB if base is None else base)
    return e


rt_ = (P.fred('VIXCLS') / P.fred('VXVCLS')).dropna()
VG = pv(rt_ > 1.05).astype(bool)
GV = pd.Series(np.where(VG, .5, 1.), ix)

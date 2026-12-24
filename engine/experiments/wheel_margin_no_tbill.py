"""User 2026-12-18: no T-bill on idle cash, always use margin to sell extra puts. Live final wheel at put leverage 1.0-2.0x,
cash earning the T-bill rate (today) vs nothing (cash_free = all cash); borrowed cash pays T-bill + 1% either way.
  deck-stack exec backend -- python -m engine.experiments.wheel_margin_no_tbill"""
import os
import engine.data as D, engine.backtest as BK
# ThetaData login fails: pin data to the 2026-12-16 cache instead of re-fetching the running year
_k = D._year_key
D._year_key = lambda kind, tk, year: (f"{kind}/{tk}/" + max(p.stem for p in (D.ROOT / kind / tk).glob(f"{year}*.parquet"))
                                      if year == 2026 else _k(kind, tk, year))
_i = BK.Backtest.__init__
BK.Backtest.__init__ = lambda s, *a, **k: _i(s, *a, **{'end': '2026-12-16', **k})
import engine.experiments.wheel as W
from engine.experiments.wheel import stats
from engine.experiments.wheel_leads_combo import run, IS, OOS

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
oos = lambda e: e[e.index >= e[IS].index[-1]]   # OOS from the last IS close: keeps the first 2024 session's return
print("cagr / sharpe / max dd | IS <=2023 | OOS 2024+")
# user follow-up: no fixed lev, borrow only the gap to sell one put more than cash covers (floor + 1 contracts)
_p, last = W.pick, {}
W.pick = lambda *a, **k: last.__setitem__("r", _p(*a, **k)) or last["r"]
extra = lambda f, right, s, sh, cash: (last["r"], int(cash // (last["r"].strike * 100)) + 1) if right == "P" and last["r"] is not None else None
for tb in (() if os.environ.get("PAGE") else (True, False)):
    kw = {} if tb else {"cash_free": 1e12}
    for nm, k in (("floor", {}), ("floor+1", {"choose": extra})):
        e, _ = run(**k, **kw)
        print(f"  {nm:8} {'T-bill ' if tb else 'no bill'} {fs(stats(e))} | {fs(stats(e[IS]))} | {fs(stats(oos(e)))}", flush=True)

if os.environ.get('PAGE'):   # chart JSON for the QQQ wheel page's "extra put on margin" tab (chart_html.py, then a tab in qqq_wheel.html)
    import json
    from engine import indicators as ind
    from engine.experiments.wheel_leads_combo import bt, sess
    (e1, log), (e0, _) = run(choose=extra), run()
    q = bt.t['QQQ']
    ns = dict(log=log, e=e1, sess=list(sess), S=q.close, x=q.ind, b=q.bars, e50=ind.ema(q.ind.adj, 50), d=lambda v: str(v)[:10], PD=0.20, DTE=7, CD=0.50)
    exec('\n'.join(open('engine/reports/qqq_chart.py').read().splitlines()[27:62]), ns)   # its wheel trade rows
    st = lambda e: {**stats(e), "cagr 2020-23": stats(e[IS])["cagr"], "cagr 2024+": stats(oos(e))["cagr"]}
    a, c = st(e1), st(e0)
    f2 = lambda s: f"{s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}"
    desc = f"""<p><b>Rule.</b> Live wheel, one change: each put sale uses the contracts cash covers plus one; margin covers the gap
(borrowed cash pays T-bill + 1%, idle cash earns the T-bill rate). Calls, roll and earnings skip unchanged.</p>
<p><b>Result (CAGR / Sharpe / DD).</b> Wheel + extra put {f2(a)}. Wheel {f2(c)}. Up to 2023 {a['cagr 2020-23'] * 100:.2f} vs {c['cagr 2020-23'] * 100:.2f}, 2024+ {a['cagr 2024+'] * 100:.2f} vs {c['cagr 2024+'] * 100:.2f}.</p>
<p><b>Caveat.</b> About 1.07x leverage: plain leverage at the same DD gives ~33.55, so no extra edge. The extra contract is a shrinking share as the account grows.
A -20% gap leaves one put with no cash behind it. Without T-bill interest: 31.33 / 1.72 / -12.42.</p>
<p>Source: <code>PAGE=1 python -m engine.experiments.wheel_margin_no_tbill</code>. Status: candidate, not in live.</p>"""
    _tmp = str("engine/reports/qqq_wheel_extra_put_chart.json") + ".tmp"
    json.dump(dict(desc=desc, title="QQQ live wheel + one extra put on margin (cash contracts + 1, 2020-03 to 2026-12-16)",
                   note=f"{len(ns['rows'])} wheel trades. Marker = strike.",
                   stats={"wheel + extra put": a, "wheel": c}, dates=[str(d.date()) for d in sess],
                   equity={"wheel + extra put": list(e1.values), "wheel": list(e0.values)},
                   names={"QQQ": dict(px=list(q.close.reindex(sess).values), trades=sorted(ns['rows']), shade=[0] * len(sess), panels=[])}),
              open(_tmp, "w"), default=float)
    os.replace(_tmp, "engine/reports/qqq_wheel_extra_put_chart.json")

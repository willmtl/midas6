"""Chart JSON for the QQQ wheel page's 'hold QQQ while RSI(14) < 30' tab (render: chart_html.py, splice into qqq_wheel.html as a new tab).
shortcut: splices daily returns (wheel.py has no buy-shares step); ignores buying back the open put and the switch; mid fills. 2026-12-20."""
import os
import dataclasses, json
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
e0, log = WH.wheel(bt, "QQQ", calls=WH.rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~WH.earnings_block(bt.sessions))
C = bt.t["QQQ"].close
d = C.diff(); RSI = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())).reindex(e0.index)  # warm-up before 2020-03
w, q = e0.pct_change().fillna(0), C.pct_change().reindex(e0.index).fillna(0); C = C.reindex(e0.index)
st = lambda e: {**WH.stats(e), "cagr 2020-22": WH.stats(e[:"2022"])["cagr"], "cagr 2023+": WH.stats(e["2022-12-30":])["cagr"],   # from the prior year-end close
                "sharpe 2020-23": WH.stats(e[:"2023"])["sharpe"], "sharpe 2024+": WH.stats(e["2023-12-29":])["sharpe"]}
S, ON = {}, {}
for t in (30, 32):
    on = ON[t] = (RSI < t).shift(1, fill_value=False)    # signal at the close, QQQ return from the next session
    S[t] = e0.iloc[0] * (1 + w.where(~on, q)).cumprod()
on = ON[30]; g = (on != on.shift(fill_value=False)).cumsum()
E = [(x.index[0], x.index[-1], len(x), RSI.shift(1)[x.index[0]], (1 + q[x.index]).prod() - 1, (1 + w[x.index]).prod() - 1) for _, x in on[on].groupby(g[on])]
tr = [[str(r[0].date()), r[1], float(r[2]) if len(r) > 2 else None, float(r[3]) if len(r) > 3 else None, str(r[4].date()) if len(r) > 4 else None,
       float(S[30].get(r[0], float("nan"))), f"wheel: {r[1]}" + (f" {r[2]:.0f}, premium {r[3]:.2f}" if len(r) > 3 else "")] for r in log]
for a, b, n, ri, qq, ww in E:
    tr += [[str(a.date()), "hold QQQ", float(C[a]), None, str(b.date()), float(S[30][a]), f"RSI(14) {ri:.1f} < 30 at the prior close: wheel paused, account in QQQ {n} session(s), until {b.date()}. QQQ {qq:+.2%} vs wheel {ww:+.2%}."]]
tr.sort(key=lambda r: r[0])
f2 = lambda s: "%.2f / %.2f / %.2f" % (s["cagr"] * 100, s["sharpe"], s["max_dd"] * 100)
s0, s30, s32 = st(e0), st(S[30]), st(S[32])
eps = "".join(f"<tr><td>{a.date()}</td><td>{b.date()}</td><td>{n}</td><td>{ri:.1f}</td><td>{qq:+.2%}</td><td>{ww:+.2%}</td><td>{qq - ww:+.2%}</td></tr>" for a, b, n, ri, qq, ww in E)
desc = f"""<p><b>Idea.</b> After a sharp drop QQQ tends to bounce the next days, and the wheel's 0.20-delta puts and below-cost calls cap that bounce.
When RSI(14) closes under 30, hold QQQ shares instead of running the wheel; go back to the wheel when RSI(14) closes at 30 or above.</p>
<p><b>Rule.</b> At the close: RSI(14) (Wilder) of QQQ &lt; 30 &rarr; from the next session the account is 100% QQQ shares (open wheel put bought back, shares bought).
RSI(14) &ge; 30 at a close &rarr; sell the shares, restart the wheel. {len(E)} episodes, {int(on.sum())} sessions since 2020-03 (about 1% of days).</p>
<p><b>Sizing.</b> Whole wheel account (cap $422,594), no leverage: same exposure as an assigned wheel.</p>
<p><b>Result (CAGR / Sharpe / max DD).</b> Live wheel {f2(s0)}. + hold QQQ while RSI(14) &lt; 30: {f2(s30)}. &lt; 32: {f2(s32)}.
Sharpe IS 2020-23 / OOS 2024+: live {s0['sharpe 2020-23']:.2f} / {s0['sharpe 2024+']:.2f}, &lt; 30 {s30['sharpe 2020-23']:.2f} / {s30['sharpe 2024+']:.2f}, &lt; 32 {s32['sharpe 2020-23']:.2f} / {s32['sharpe 2024+']:.2f}.</p>
<p><b>Robustness.</b> Every threshold 28-36 beats live (EOD Sharpe 1.84-1.98 vs 1.81). Holding longer (until RSI 40 or 50, or 5-20 sessions) loses.
Signal at 15:50 instead of the close: 1.88 EOD / 1.69 15:50. Without the 2 best days (2020-03-13, 2026-11-23): live 1.78 / 1.60 vs &lt; 30 1.82 / 1.64.
Before 2020 (2014-19) QQQ's next day after RSI &lt; 30 averaged +1.70% (8 days, 75% up); SPY +0.64%, DIA +0.67%, IWM -0.27%. Small sample: real but small edge.</p>
<p><b>Risk.</b> In the bad case QQQ keeps falling with no put premium to cushion it; the episode exits at the first close back over 30.
Switching costs (put buy-back spread, share commissions) are not modelled.</p>
<p><b>Episodes (&lt; 30).</b></p><table><tr><th>start</th><th>end</th><th>sessions</th><th>RSI</th><th>QQQ</th><th>wheel</th><th>edge</th></tr>{eps}</table>
<p><b>Not modelled.</b> This is a splice of daily returns: wheel.py has no buy-shares step, so the open put's buy-back and the switch are ignored. Options at 15:50 (run with _run_1550.py).</p>
<p>Source: <code>engine/experiments/wheel_rsi30_page.py</code>, RESEARCH_LOG 2026-12-20 RSI(14) &lt; 30 hold QQQ. Status: candidate, not in live.</p>"""
_tmp = str("engine/reports/qqq_wheel_rsi30_chart.json") + ".tmp"
json.dump(dict(desc=desc, title="QQQ wheel + hold QQQ while RSI(14) < 30 (live wheel paused, splice of daily returns, 2020-03 to now)",
               note=f"Shaded = account in QQQ shares. {len(E)} RSI(14) < 30 episodes; the other markers are the live wheel's trades.",
               stats={"wheel + hold QQQ RSI < 30": s30, "wheel (live)": s0, "wheel + hold QQQ RSI < 32": s32},
               dates=[str(x.date()) for x in e0.index],
               equity={"wheel + hold QQQ RSI < 30": list(S[30].values), "wheel (live)": list(e0.values), "wheel + hold QQQ RSI < 32": list(S[32].values)},
               names={"QQQ": dict(px=list(C.values), trades=tr, shade=[int(x) for x in on], panels=[])}),
          open(_tmp, "w"), default=float)
os.replace(_tmp, "engine/reports/qqq_wheel_rsi30_chart.json")
print(f2(s0), f2(s30), f2(s32), len(E), int(on.sum()), {k: round(v, 2) for k, v in s30.items() if 'sharpe' in k}, {k: round(v, 2) for k, v in s0.items() if 'sharpe' in k})

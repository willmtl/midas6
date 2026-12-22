"""QQQ wheel 'down+intra +roll' (next-session fills): price, every trade with the portfolio value after it and the
rule that caused it, equity vs buy-hold -> reports/qqq_wheel_chart.json."""
import os
import dataclasses, json, sys
SPREAD = sys.argv[1:] == ["spread"]   # spread: earn + held-shares bull put 0.10/0.02 x2 per 100 shares
if SPREAD:
    sys.argv[1:] = ["earn"]
BEST = sys.argv[1:] in (["best"], ["calls50"], ["p20"], ["earn"])   # best: weekly, resale at the expiry close, calls allowed under cost
C50 = sys.argv[1:] in (["calls50"], ["p20"], ["earn"])   # calls50: best with ~50-delta calls
P20 = sys.argv[1:] in (["p20"], ["earn"])   # p20: calls50 with ~20-delta puts
EARN = sys.argv[1:] == ["earn"]   # earn: p20, no new put while a mega cap reports within 10 days
PD = 0.20 if P20 else 0.25
CD = 0.50 if C50 else 0.20
DTE = 7 if sys.argv[1:] in (["weekly"], ["best"], ["calls50"], ["p20"], ["earn"]) else 30   # weekly: ~7-day options instead of ~30-day
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
t, x, b = bt.t["QQQ"], bt.t["QQQ"].ind, bt.t["QQQ"].bars
e, log = wheel(bt, "QQQ", rules(bt, "QQQ")["down+intra"], True, PD, hold_under=not BEST, dte=DTE, exp_same=BEST, cd=CD, puts=~earnings_block(bt.sessions) if EARN else None)
if SPREAD:
    from engine.experiments.wheel_gated_put_check import path, LOG, SIT
    g, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
    e = (g / g.iloc[0] * e.iloc[0]).reindex(e.index).ffill()
sess, S, e50 = list(e.index), t.close, ind.ema(x.adj, 50)
bh = x.adj.reindex(e.index); bh = bh / bh.iloc[0] * e.iloc[0]
d = lambda v: str(v)[:10]
rows, short, prev = [], None, None
for l in log + [(e.index[-1], "end")]:
    day, kind = l[0], l[1]
    if short and kind not in ("assigned", "called away", "rolled") and not (kind == "end" and short["exp"] > day):   # nothing happened to it before the next event: it expired (still open at the data end: not)
        ex = max(s for s in sess if s <= short["exp"] and s <= day)
        rows.append([d(ex), "expired", short["k"], None, None, round(e[ex]),
                     f"Expiry: QQQ closed {S[ex]:.2f}, {'above' if short['r'] == 'P' else 'below'} the {short['k']:g} strike, so the "
                     f"{'put' if short['r'] == 'P' else 'call'} expired worthless and the {short['bid']:.2f} premium was kept."])
        short = None
    if kind == "end":
        break
    if kind.startswith("sold"):
        r, k, bid, exp = kind[-1], l[2], l[3], l[4]
        if r == "P":
            why = ("The put was closed early the session before, so a new one is sold." if prev == "rolled" else
                   f"No shares and no open option: the rule always sells a ~{PD * 100:.0f}-delta ~{DTE}-day put, all cash as collateral.")
        else:
            sd = sess[sess.index(day) - 1]
            why = (f"Holding shares, call signal on {d(sd)}: QQQ {(x.adj[sd] / e50[sd] - 1) * 100:+.1f}% vs its EMA50 (below), "
                   f"Sortino {x.isortino[sd]:.2f} (< 0), closed {(x.adj[sd] / b.adj_open[sd] - 1) * 100:+.1f}% vs its open (selling during the day). "
                   f"Sell a ~{CD * 100:.0f}-delta ~{DTE}-day call on all shares.")
        rows.append([d(day), kind, k, bid, d(exp), round(e[day]), why + f" Premium {bid:.2f} x 100 per contract."])
        short = dict(r=r, k=k, bid=bid, exp=exp, spot=S[day])
    elif kind == "assigned":
        rows.append([d(day), kind, short["k"], None, None, round(e[day]),
                     f"Expiry: QQQ closed {S[day]:.2f}, under the {short['k']:g} put strike, so the shares are bought at {short['k']:g} "
                     f"(net cost {short['k'] - short['bid']:.2f} after the premium). Hold them; calls only on a call signal."]); short = None
    elif kind == "called away":
        rows.append([d(day), kind, short["k"], None, None, round(e[day]),
                     f"Expiry: QQQ closed {S[day]:.2f}, above the {short['k']:g} call strike, so the shares are sold at {short['k']:g}. Back to cash."]); short = None
    elif kind == "rolled":
        rows.append([d(day), kind, short["k"], None, None, round(e[day]),
                     f"QQQ fell to {S[day]:.2f}, under its {short['spot']:.2f} when the put was sold, but the put still costs less than "
                     f"the {short['bid']:.2f} received: buy it back next session (lock the gain) and sell a new, lower one."]); short = None
    prev = kind
r2 = lambda v: None if v != v else round(float(v), 2)
cv = (S / x.adj).reindex(e.index)   # EMA50 is on adjusted prices: rescale to the raw close plotted
sig = rules(bt, "QQQ")["down+intra"].reindex(e.index).fillna(False)
pk = S.reindex(e.index).cummax(); pk_low = S.reindex(e.index).groupby(pk).cummin()   # running high and lowest close since it
DESC = f"""<p><b>Idea.</b> A wheel on QQQ: sell cash-secured puts until assigned, then hold the shares and sell covered calls only when
the trend turns down, so the shares keep the upside in rallies and the calls collect premium when QQQ is weak.</p>
<p><b>When flat (no shares, no option).</b> Sell a ~{PD * 100:.0f}-delta put expiring in ~{DTE} days (the listed expiry closest to {DTE} days,
delta within {PD - 0.1:.2f}-{PD + 0.1:.2f}), as many contracts as the cash secures. The premium is the bid, after costs.</p>
{"<p><b>Earnings skip.</b> No new put while AAPL, MSFT, NVDA, AMZN, META or GOOGL reports within the next 10 days (report day or the day after): the cash waits in T-bills, and the next put is sold once the window has passed. Shares already held are not affected.</p>" if EARN else ""}
<p><b>Early close of a put ("rolled").</b> If QQQ is below its price when the put was sold but the put can be bought back for
less than the premium received (time decay outran the drop), buy it back at the ask and sell a new put the next session.</p>
<p><b>Expiry.</b> Settled on the expiry-day close. Put in the money: the shares are bought at the strike (assigned); the cost
basis is strike minus the premium. Call in the money: the shares are sold at the strike (called away), back to cash.
Otherwise the option expires worthless and the premium is kept.</p>
<p><b>While holding shares.</b> Sell a ~{CD * 100:.0f}-delta ~{DTE}-day call on all shares only when all three legs of the call signal hold
on the previous close (pink shading): QQQ below its 50-day EMA, its rolling Sortino score (our custom indicator: downside-risk
adjusted return of QQQ net of SPY) under 0, and a red day (close under open).{"" if BEST else """ Never sell a call while the close is under the
cost basis (\"no calls under cost\"), so an assignment is not locked in at a loss."""} Otherwise just hold the shares (blue band).</p>
<p><b>Execution.</b> Signals on the close of day D, fills at the close of the next session (D+1) from that day's option quotes{". Exception: when an option expires worthless, the next one is sold at that same expiry-day close (no day lost per cycle)" if BEST else ""}.
Idle cash earns the T-bill rate. Open options are marked at intrinsic value in the equity curve. Test period 2020-03 to now.</p>
<p><b>Indicators below the chart.</b> Rolling Sortino with its 0 line, close vs open (%), and the EMA50 overlay on the price.</p>"""
WHY = {"2020-03": "COVID-19 crash", "2020-09": "tech pullback after the summer 2020 melt-up",
       "2021-02": "bond yields jump, rotation out of growth stocks", "2021-11": "Fed hikes against 40-year-high inflation",
       "2024-07": "rotation out of mega-cap tech after soft CPI, then the yen carry-trade unwind and a weak jobs report",
       "2025-02": "tariff fears, then the April 2 tariffs; bottom the day before the 90-day pause",
       "2025-10": "AI-bubble fears in Nov 2025, then the US-Iran war (from end of Feb 2026) and the oil spike",
       "2026-06": "chip selloff: doubts about AI capex payoff, a more hawkish Fed, Samsung and DeepSeek chip news",
       "2026-10": "doubts about AI capex payoff after Big Tech earnings, midterm blue-wave fears"}   # 2025-10+ from web news searches 2026-12-15
DD = []
for p0, g in S.reindex(e.index).groupby(pk):                  # one drawdown per running high: peak to the lowest close before a new high
    if g.min() / p0 - 1 <= -0.10:
        why = WHY.get(d(g.index[0])[:7], "cause not known")
        rows += [[d(g.index[0]), "QQQ peak", None, None, None, round(e[g.index[0]]), f"Running high {p0:.2f} before a {(g.min() / p0 - 1) * 100:.1f}% drawdown: {why}."],
                 [d(g.idxmin()), "QQQ bottom", None, None, None, round(e[g.idxmin()]), f"Lowest close {g.min():.2f}, {(g.min() / p0 - 1) * 100:.1f}% under the {d(g.index[0])} peak: {why}."]]
        DD.append(f"<tr><td>{d(g.index[0])}</td><td>{p0:.2f}</td><td>{d(g.idxmin())}</td><td>{g.min():.2f}</td><td>{(g.min() / p0 - 1) * 100:.1f}%</td><td>{WHY.get(d(g.index[0])[:7], 'not known')}</td></tr>")
if SPREAD:
    rows += [[d(en), "sold spread", ks, None, d(xs), round(e[en]), f"Holding shares: bull put spread, sell the {ks:g} put (~0.10 delta), buy the {kl:g} put (~0.02 delta), "
              f"same expiry, {n / 100:.0f} spreads (2 per 100 shares), held to expiry and settled at intrinsic."] for en, xs, ks, kl, n in LOG]
    DESC += "<p><b>Extra: bull put spread while holding shares.</b> On every day the wheel holds shares (with or without a call open), sell a ~7-day ~0.10-delta put and buy a ~0.02-delta put of the same expiry, 2 spreads per 100 shares, $0.65 per contract and a quarter of each leg's bid/ask spread as slippage. Held to expiry, settled at intrinsic, never assigned (loss paid in cash, on margin while short). Max loss per spread = width minus credit.</p>"
rows.sort(key=lambda r: r[0])
DESC += "<p><b>Drawdowns of 10% or more</b> (blue line: running peak; red line: lowest close since it).</p><table><tr><th>peak</th><th>close</th><th>bottom</th><th>close</th><th>depth</th><th>reason</th></tr>" + "".join(DD) + "</table>"
_dst = f"engine/reports/qqq_wheel{'_spread' if SPREAD else '_earn' if EARN else '_p20' if P20 else '_calls50' if C50 else '_best' if BEST else '_weekly' if DTE == 7 else ''}_chart.json"
_tmp = str(_dst) + ".tmp"
json.dump(dict(desc=DESC, title=f"QQQ wheel: down+intra +roll, {DTE}-day options{", 20-delta puts" if P20 else ""}{", earnings skip" if EARN else ""}{" + held-shares bull put spread 0.10/0.02 x2" if SPREAD else ""}{", 50-delta calls" if C50 else ""} (next-session fills{", resale at the expiry close" if BEST else ""}, 2020-03 to now)",
               note=f"Always a ~{PD * 100:.0f}-delta ~{DTE}-day put when flat{' (none while a mega cap reports within 10 days)' if EARN else ''}. Call (~{CD * 100:.0f} delta, {DTE} days) only when holding shares{"" if BEST else " above their cost"} and the call signal is on: "
                    "close under EMA50 and Sortino < 0 and close under the open. Shaded in the bottom panels: call signal on.",
               stats=dict(wheel=stats(e), buyhold=stats(bh)), dates=[d(v) for v in e.index],
               equity=dict(wheel=[round(float(v)) for v in e], buyhold=[round(float(v)) for v in bh]),
               names={"QQQ": dict(px=[round(float(S[v]), 2) for v in e.index], trades=rows, shade=[int(v) for v in sig],
                                  overlay={"EMA50": [r2(v) for v in (e50.reindex(e.index) * cv)], "peak": [r2(v) for v in pk], "bottom since peak": [r2(v) for v in pk_low]},
                                  panels=[dict(title="Rolling Sortino (DD score vs SPY): under 0 is one leg of the call signal",
                                               series={"Sortino": [r2(v) for v in x.isortino.reindex(e.index)]}, lines=[0]),
                                          dict(title="Close vs open (%): under 0 (red day) is one leg of the call signal",
                                               series={"close vs open %": [r2(v) for v in ((x.adj / b.adj_open - 1) * 100).reindex(e.index)]}, lines=[0], bars=True)])}),
          open(_tmp, "w"), default=float)
os.replace(_tmp, _dst)

"""49-name book, current rule, 10 slots, next-session fills: every trade with the book value after it and the reason,
per-name price and the indicators the rule uses -> reports/book_chart.json (rendered by chart_html.py)."""
import os
import dataclasses, json, sys
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats
NEW = tuple(open("engine/reports/top50_new.txt").read().split())
U = MAG7 + OTHERS + NEW
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + U), "2020-03-02")
bear = bt.regime.isin(("bear", "strong_bear"))
X = {}
for k in U:
    x, b = bt.t[k].ind, bt.t[k].bars
    rv = x.adj.pct_change().rolling(20).std() * 100
    m = ind.dmi(b.adj_high, b.adj_low, b.adj_close)
    X[k] = pd.DataFrame(dict(rsi=x.rsi, sg=x.rsi_sig, rv=rv, rvm=rv.rolling(252).median(), hv=rv > rv.rolling(252).median(),
                             bear=bear.reindex(x.index).fillna(False), adx=m.adx, pdi=m.pdi, mdi=m.mdi,
                             sdn=(m.adx > 25) & (m.mdi > m.pdi), srt=x.isortino))
def rule(k, d):
    x = X[k]
    if x.bear.get(d, False):
        return 0.25, 30, 60
    return (0.25, 30, 70) if x.sdn.get(d, False) else (0.40, 7 if x.hv.get(d, False) else 30, 70)
NEWR = sys.argv[1:] == ["new"]   # new call rule: RSI>=70 (60 bear) and Sortino under its signal; rank by the Sortino signal
I = {k: bt.t[k].ind for k in U}
cr = {k: ((X[k].rsi >= 70) | (X[k].bear & (X[k].rsi >= 60))) & (I[k].isortino < I[k].isortino_sig).reindex(X[k].index).fillna(False) for k in U}
for k in U:
    X[k]["ss"] = I[k].isortino_sig
e, log, inv = book(bt, U, 10, adapt=rule, hold_under=True, **(dict(calls=cr, rank={k: I[k].isortino_sig for k in U}) if NEWR else {}))
a = e.attrs; tot = e.iloc[-1] - e.iloc[0]; a["options"] = tot - a["interest"] - a["shares"]
PL = ", ".join(f"{k} {v / e.iloc[0]:+.0%} ({v / tot:.0%} of profit)" for k, v in a.items())
print("P&L on start capital:", PL)
e = pd.Series(e)
adj = pd.DataFrame({k: bt.t[k].ind.adj for k in U}).reindex(e.index)
ew = (1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod() * e.iloc[0]
sess = list(e.index); prev = lambda g: sess[max(sess.index(g) - 1, 0)]
d = lambda v: str(v)[:10]; r1 = lambda v: None if pd.isna(v) else round(float(v), 1)
T = {k: [] for k in U}; open_, basis = {}, {}
def expire(tk, upto):
    s = open_.pop(tk, None)
    if s and s["exp"] <= upto:
        ex = max(v for v in sess if v <= s["exp"]); S = bt.t[tk].close[ex]
        T[tk].append([d(ex), "expired", s["k"], None, None, round(e[ex]), f"Expiry: {tk} closed {S:.2f}, {'above' if s['r'] == 'P' else 'below'} "
                      f"the {s['k']:g} strike, so the {'put' if s['r'] == 'P' else 'call'} expired worthless and the {s['bid']:.2f} premium was kept."])
for l in sorted(log, key=lambda l: l[0]):
    day, tk, kind = l[:3]; x, S = X[tk], bt.t[tk].close
    if kind in ("put", "call"):
        expire(tk, day)
        k, exp, bid, n = l[3], l[4], l[5], l[6]; sd = prev(day)
        if kind == "put":
            dl, days, _ = rule(tk, sd)
            br = ("SPY in a bear regime" if x.bear.get(sd, False) else
                  f"strong downtrend (ADX {x.adx[sd]:.0f} > 25, -DI {x.mdi[sd]:.0f} > +DI {x.pdi[sd]:.0f})" if x.sdn.get(sd, False) else
                  f"20-day vol {x.rv[sd]:.2f}% {'above' if x.hv.get(sd, False) else 'under'} its 1-year median {x.rvm[sd]:.2f}%")
            why = (f"Signal {d(sd)}: RSI {x.rsi[sd]:.1f} crossed under its signal {x.sg[sd]:.1f} while under 50; a free slot "
                   f"(10), candidates ranked by {'the Sortino signal' if NEWR else 'Sortino'} ({(x.ss if NEWR else x.srt)[sd]:.2f} here). {br}: {dl:.2f}-delta {days}-day put, "
                   f"{n} contracts, 1/10 of the book.")
        else:
            _, _, thr = rule(tk, sd)
            why = (f"Holding assigned shares (cost {basis.get(tk, 0):.2f}), RSI {x.rsi[sd]:.1f} >= {thr} on {d(sd)}"
                   f"{' (bear regime: 60)' if thr == 60 else ''}{f' and Sortino {x.srt[sd]:.2f} under its signal {x.ss[sd]:.2f}' if NEWR else ''}, close {S[sd]:.2f} above the cost: sell a 0.20-delta 30-day call on all {n * 100} shares.")
        T[tk].append([d(day), "sold " + kind[0].upper(), k, bid, d(exp), round(e[day]), why + f" Premium {bid:.2f} x 100 x {n}."])
        open_[tk] = dict(r=kind[0].upper(), k=k, bid=bid, exp=exp)
    elif kind == "assigned":
        s = open_.pop(tk); basis[tk] = s["k"] - s["bid"]
        T[tk].append([d(day), kind, s["k"], None, None, round(e[day]), f"Expiry: {tk} closed {S[day]:.2f}, under the {s['k']:g} put strike: "
                      f"shares bought at {s['k']:g} (cost {basis[tk]:.2f} after the premium). Hold; call when RSI gets overbought."])
    elif kind == "called away":
        s = open_.pop(tk)
        T[tk].append([d(day), kind, s["k"], None, None, round(e[day]), f"Expiry: {tk} closed {S[day]:.2f}, above the {s['k']:g} call strike: "
                      f"shares sold at {s['k']:g} (cost {basis.get(tk, 0):.2f}). Slot free."])
    elif kind == "sold":
        sd = prev(day)                                              # logged on the fill session; the signal is the session before
        if tk in open_ and open_[tk]["exp"] <= sd:                  # a call that expired worthless earlier (not logged): not bought back
            expire(tk, sd)
        s = open_.pop(tk, None)
        T[tk].append([d(day), "sold shares", None, None, None, round(e[day]), f"RSI cross-down signal again on {d(sd)} "
                      f"(RSI {x.rsi[sd]:.1f} under signal {x.sg[sd]:.1f}, under 50) with the close {S[sd]:.2f} above the cost "
                      f"{basis.get(tk, 0):.2f}: shares sold at this session's close {S[day]:.2f}{' and the call (in profit) bought back' if s else ''}. Slot free."])
for tk in list(open_):
    expire(tk, e.index[-1])
names = {}
for tk in sorted(U, key=lambda k: -len(T[k])):
    x = X[tk].reindex(e.index)
    A = pd.Series(1.0, e.index)
    for sd, r in bt.t[tk].splits.items(): A[A.index < sd] *= r     # chart in post-split prices; table keeps traded prices
    names[tk] = dict(px=[r1(v) for v in bt.t[tk].close.reindex(e.index)], adj=list(A), trades=T[tk], shade=[int(v) for v in x.bear.fillna(False)],
                     panels=[dict(title="RSI(14) and its signal (EMA14): put on a cross-down under 50, call at 70 (60 in a bear regime)",
                                  series={"RSI": [r1(v) for v in x.rsi], "signal": [r1(v) for v in x.sg]}, lines=[50, 60, 70]),
                             dict(title="ADX / +DI / -DI: ADX > 25 and -DI > +DI = strong downtrend, 0.25-delta 30-day put",
                                  series={"ADX": [r1(v) for v in x.adx], "+DI": [r1(v) for v in x.pdi], "-DI": [r1(v) for v in x.mdi]}, lines=[25]),
                             dict(title="20-day realized vol (daily %) vs its 1-year median: above = 7-day 0.40-delta put, under = 30-day",
                                  series={"RV20": [None if pd.isna(v) else round(float(v), 2) for v in x.rv], "1y median": [None if pd.isna(v) else round(float(v), 2) for v in x.rvm]}, lines=[]),
                             dict(title="Rolling Sortino (DD score vs SPY): ranks the put candidates, highest first",
                                  series={"Sortino": [None if pd.isna(v) else round(float(v), 2) for v in x.srt], "signal (EMA7)": [None if pd.isna(v) else round(float(v), 2) for v in x.ss]}, lines=[0])])
cnt = lambda k: sum(1 for l in log if l[2] == k)
CALLR = ("RSI(14) at or above 70 (60 when SPY is in a bear regime) <i>and</i> the name's rolling Sortino score under its signal line "
         "(EMA7 of the score: risk-adjusted momentum fading)" if NEWR else "RSI(14) at or above 70 (60 when SPY is in a bear regime)")
DESC = f"""<p><b>Idea.</b> A book of up to 10 cash-secured put / covered-call positions on 49 large caps (Mag 7, large-cap leaders
and the top-50 list). Puts are sold on short pullbacks in each name, sized and timed by regime, trend and volatility;
assigned shares are held and covered with calls only when the name is overbought, then resold.</p>
<p><b>Entry signal (puts).</b> On a day's close, RSI(14) crosses down through its signal line (EMA14 of RSI) while RSI is under 50:
a pullback. When there are more signals than free slots, candidates are ranked by
{"the Sortino signal line (EMA7 of the rolling Sortino score)" if NEWR else "the rolling Sortino score"}, highest first. The Sortino score is our custom
indicator: downside-risk adjusted return of the stock net of SPY. The last name called away gets no new put until another name is called away.</p>
<p><b>Which put (regime, trend, volatility).</b>
<br>- SPY in a bear or strong-bear regime (pink shading): defensive 0.25-delta 30-day put.
<br>- Strong downtrend in the name (ADX over 25 and -DI above +DI): 0.25-delta 30-day put.
<br>- Otherwise 0.40-delta put: 7 days if the 20-day realized volatility is above its 1-year median (rich, fast-decaying premium),
30 days if it is below.
<br>The listed expiry closest to the target days, delta within &plusmn;0.10 of the target, premium = bid after costs.</p>
<p><b>Sizing.</b> Each put is ~1/10 of the book (one slot), as many contracts as that amount and the cash not already backing
open puts secure. At most 10 names at once.</p>
<p><b>Expiry.</b> Settled on the expiry-day close. Put in the money: shares bought at the strike, cost basis = strike minus premium.
Call in the money: shares sold at the strike, the slot is freed. Otherwise the option expires and the premium is kept.</p>
<p><b>Holding shares (blue band).</b> Sell a 0.20-delta 30-day call on all shares when {CALLR}. No calls while the close is under the
cost basis ("no calls under cost"), so an assignment is never capped at a loss.</p>
<p><b>Resale.</b> While holding shares, a new entry signal with the close above the cost basis sells the shares at the next close
(an open call is bought back first only if it is worth less than its premium; otherwise wait for it).</p>
<p><b>Execution.</b> Signals on the close of day D, fills at the next session's close from that day's option quotes. Splits adjust
shares, strikes and basis. Idle cash earns the T-bill rate. Open options are marked at intrinsic in the equity curve. 2020-03 to now.
Equity is compared with an equal-weight buy-and-hold of the same 49 names.</p>
<p><b>Indicators below the chart.</b> RSI and its signal (entry, 60/70 call levels), ADX / +DI / -DI (strong downtrend),
20-day realized volatility vs its 1-year median (7 vs 30 days), rolling Sortino and its signal (ranking{" and the call filter" if NEWR else ""}).</p>"""
_dst = f"engine/reports/book_{'new' if NEWR else 'current'}_chart.json"
_tmp = str(_dst) + ".tmp"
json.dump(dict(desc=DESC, title="Book: 49 large caps, 10 slots, " + ("new call rule (RSI>=70 and Sortino under its signal), ranked by the Sortino signal" if NEWR else "current rule") + ", no calls under cost (next-session fills)",
               note=f"P&L on start capital: {PL}. {cnt('put')} puts, {cnt('call')} calls, {cnt('assigned')} assigned, {cnt('called away')} called away, {cnt('sold')} shares resold. "
                    "Shaded: SPY in a bear / strong-bear regime (defensive puts, calls from RSI 60). Value after = whole book.",
               stats={"book": stats(e), "equal weight 49": stats(ew)}, dates=[d(v) for v in e.index],
               equity={"book": [round(float(v)) for v in e], "equal weight 49": [round(float(v)) for v in ew]}, names=names),
          open(_tmp, "w"))
os.replace(_tmp, _dst)

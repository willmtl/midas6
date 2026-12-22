"""Real switch, live QQQ wheel alone (no overlays): at a close with QQQ RSI(14) < 30 buy back the open option (marked at that
session's ask: the 15:50 chain under _run_1550), sell the QQQ shares, buy the 3 most oversold top-cap QQQ names (own RSI(14)),
equal weight, names fixed; sell them at the first close with RSI >= 30 and restart the wheel (a fresh run: new 0.20 put that session).
Stock commissions $0.005/share each way. Variants: rebounding (only names up on the day; entry waits for one);
keep the open put (one wheel run, no new puts while holding, basket bought on margin at rate + 1%; approx Reg-T margin report).
shortcut: RSI and stock trades at the close (no cached 15:50 stock bars); adj_close has no dividends. 2026-12-20."""
import dataclasses, json, numpy as np, pandas as pd
import engine.data as D
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
DOC = __doc__
CAP, COM = 422_594, 0.005
def run(start, cap, puts_on=None):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), start)
    p = ~WH.earnings_block(bt.sessions)
    if puts_on is not None: p = p & puts_on.reindex(p.index, fill_value=True)
    return WH.wheel(bt, "QQQ", calls=WH.rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5,
                    cap=cap, puts=p, marks=True)[0], bt
e0, bt = run("2020-03-02", CAP)
sess = e0.index
C = bt.t['QQQ'].close
d = C.diff(); RSI_ = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())).reindex(sess)
NDX = {'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'AVGO', 'TSLA', 'MU'}   # shortcut: hand-kept, as in wheel_combo_rsi30
TOP = pd.Series({pd.Timestamp(k): [x for x in v if x in NDX] for k, v in json.load(open('engine/.cache/top10_pit.json')).items()}).sort_index().reindex(sess, method='ffill')
PX = pd.DataFrame({t: D.bars(t, '2019-01-01').adj_close for t in NDX})
RS = PX.apply(lambda c: 100 - 100 / (1 + c.diff().clip(lower=0).ewm(alpha=1 / 14).mean() / (-c.diff().clip(upper=0)).ewm(alpha=1 / 14).mean())).reindex(sess)
PX = PX.reindex(sess); R = PX.pct_change()
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
def entry(d, rebound):
    names = [t for t in TOP[d] if not rebound or R.loc[d, t] > 0]
    return sorted(names, key=lambda t: RS.loc[d, t])[:3] if RSI_[d] < 30 else []
def exit_after(d0):
    k = sess.get_loc(d0) + 1
    while k < len(sess) - 1 and RSI_.iloc[k] < 30: k += 1
    return sess[k]
def basket(d0, d1, v, names):                        # value path (d0, d1], sale commission at d1
    sh = {t: v / len(names) / PX.loc[d0, t] for t in names}
    val = sum(PX.loc[d0:d1, t].iloc[1:] * n for t, n in sh.items())
    val.iloc[-1] -= COM * sum(sh.values()); return val, COM * sum(sh.values())
def switch(rebound=False):
    out, start, cap, eps = [], sess[0], CAP, []
    while True:
        w = run(start, cap)[0]
        d0 = next((d for d in w.index[1:] if entry(d, rebound)), None)
        if d0 is None: out.append(w); break
        names = entry(d0, rebound); v = w[d0] - COM * w[d0] / C[d0]           # shares sale commission (upper bound: all in shares)
        com = COM * v / len(names) * sum(1 / PX.loc[d0, t] for t in names); v -= com
        d1 = exit_after(d0); val, _ = basket(d0, d1, v, names)
        out += [w[:d0].iloc[:-1], pd.Series({d0: v}), val]
        eps.append((d0.date(), d1.date(), ' '.join(names), len(val), (val.iloc[-1] / v - 1) * 100, (C[d1] / C[d0] - 1) * 100))
        if d1 == sess[-1]: break
        start, cap = d1, val.iloc[-1]
    x = pd.concat(out); return x[~x.index.duplicated(keep='last')], eps
def keep():                                           # open put kept; basket on margin; no new puts while holding
    hold, eps, d = pd.Series(False, sess), [], sess[1]
    while d is not None:
        d0 = next((x for x in sess[sess.get_loc(d):] if entry(x, False)), None)
        if d0 is None: break
        d1 = exit_after(d0); hold[d0:d1] = True; hold[d1] = False; eps.append((d0, d1, entry(d0, False)))
        d = sess[sess.get_loc(d1) + 1] if d1 < sess[-1] else None
    w = run(sess[0], CAP, ~hold)[0]; pnl, gross = pd.Series(0.0, sess), pd.Series(0.0, sess)
    for d0, d1, names in eps:
        v = w[d0] + pnl[:d0].sum(); com = COM * v / len(names) * sum(1 / PX.loc[d0, t] for t in names)
        val, com2 = basket(d0, d1, v, names); val.iloc[-1] += com2
        rate = (bt.rate.reindex(val.index).fillna(0) + 0.01) / 252
        p = val.diff().fillna(val.iloc[0] - v) - rate * v; p.iloc[0] -= com; p.iloc[-1] -= com2
        pnl[p.index] += p; gross[val.index[:-1]] = val.iloc[:-1]
    tot = w + pnl.cumsum()
    req = 0.25 * gross + 0.20 * w.where(gross > 0, 0)                     # approx Reg-T: 25% long stock + 20% of put notional (~ wheel equity)
    return tot, ((gross + w.where(gross > 0, 0)) / tot).max(), ((tot - req) / tot)[gross > 0].min()
out = [DOC, f"{'':48s} full 2020-03..        | IS 2020-23            | OOS 2024+", f"{'live wheel (marks at ask), no switch':48s} {st(e0)}"]
for lbl, rb in (('switch: 3 most oversold, fixed', False), ('switch: rebounding names only', True)):
    x, eps = switch(rb); out.append(f"{lbl:48s} {st(x)}")
    out.append(pd.DataFrame(eps, columns=['in', 'out', 'names', 'sessions', 'basket %', 'QQQ %']).round(2).to_string())
tot, lev, exl = keep()
out += [f"{'keep the open put, basket on margin':48s} {st(tot)}", f"  peak gross/equity {lev:.2f}x; min excess liquidity (approx Reg-T) {exl * 100:.1f}% of equity; liquidation if < 0"]
print('\n'.join(out)); open('engine/reports/wheel_rsi_switch.txt', 'w').write('\n'.join(out) + '\n')

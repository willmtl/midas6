"""Best combo CAGR (no liquidation risk) S5+D = live wheel + held-shares 0.20/0.05 put spread + 1% double calendar, plus hold QQQ while RSI(14) < 30.
shortcut: splices daily returns (whole account in QQQ on signal days, overlays paused); ignores the switch and buying back open options; mid fills. 2026-12-20."""
import numpy as np, pandas as pd
from engine.experiments.income_etfs import total_return
DOC = __doc__                                        # exec below overwrites __doc__
src = open('engine/experiments/wheel_combo_full.py').read()
exec(src.split('print("cagr/sharpe/dd')[0])          # e (live wheel) and rows: every stack's dollar P&L (A, S5, S0, D, L, H)
C = bt.t['QQQ'].close
d = C.diff(); RSI = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
q = total_return('QQQ', '2019-01-01')[0].pct_change().reindex(e.index).fillna(0)   # total return: holding QQQ earns its dividends (bars are split-adjusted only)
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
# QQQ names in the PIT top 10 by market cap (list order = rank); shortcut: hand-kept Nasdaq-100 set, BABA/TSM/BRK-B and the rest are not in QQQ
import json, engine.data as D
NDX = {'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'AVGO', 'TSLA', 'MU'}
TOP = {pd.Timestamp(k): [x for x in v if x in NDX] for k, v in json.load(open('engine/.cache/top10_pit.json')).items()}
TOP = pd.Series(TOP).sort_index().reindex(e.index, method='ffill')
R = pd.DataFrame({t: D.bars(t, '2019-01-01').adj_close for t in NDX}).reindex(e.index)
RS = R.apply(lambda c: 100 - 100 / (1 + c.diff().clip(lower=0).ewm(alpha=1 / 14).mean() / (-c.diff().clip(upper=0)).ewm(alpha=1 / 14).mean()))
R = R.pct_change()
def pick(n, by=None):                                # equal weight, names chosen at the prior close
    out = pd.Series(0.0, e.index)
    for i in range(1, len(e)):
        names = TOP.iloc[i - 1]
        if by is not None: names = sorted(names, key=lambda t: by.iloc[i - 1][t])
        out.iloc[i] = R.iloc[i][names[:n]].mean()
    return out
def pick_once(n, by, out_=lambda i, k, names: RSI_.iloc[i] >= 30):   # names fixed at the first signal close, held until out_ fires at a close
    out, hold, names, k = pd.Series(0.0, e.index), pd.Series(False, e.index), None, 0
    for i in range(1, len(e)):
        if names is None and RSI_.iloc[i - 1] < 30: names, k = sorted(TOP.iloc[i - 1], key=lambda t: by.iloc[i - 1][t])[:n], 0
        elif names is not None and out_(i - 1, k, names): names = None
        if names: out.iloc[i], hold.iloc[i], k = R.iloc[i][names].mean(), True, k + 1
    return out, hold
RSI_ = RSI.reindex(e.index)
ALT = {'QQQ': q, '3 most oversold (own RSI)': pick(3, RS), '3 most oversold, fixed per episode': pick_once(3, RS)}
for lbl, f in {'until QQQ RSI > 40': lambda i, k, nm: RSI_.iloc[i] > 40, 'until QQQ RSI > 50': lambda i, k, nm: RSI_.iloc[i] > 50,
               'until the 3 names avg RSI > 50': lambda i, k, nm: RS.iloc[i][nm].mean() > 50,
               '5 sessions': lambda i, k, nm: k >= 5, '10 sessions': lambda i, k, nm: k >= 10, '20 sessions': lambda i, k, nm: k >= 20}.items():
    ALT[f'3 most oversold, fixed, {lbl}'] = pick_once(3, RS, f)   # top 3/5 by cap and least oversold: RESEARCH_LOG 2026-12-20
out = [DOC, "CAGR / Sharpe / max DD (%)  [all | IS 2020-23 | OOS 2024+]"]
for name, x in ((k, e + p) for k, p in rows.items()):
    out.append(f"{name:28s} {st(x)}")
    for t in (30,):
        on = (RSI < t).shift(1, fill_value=False).reindex(e.index, fill_value=False)
        for a, r in ALT.items():
            r, on_ = r if isinstance(r, tuple) else (r, on)
            out.append(f"{name + f' + RSI < {t} hold {a}':58s} {st(x.iloc[0] * (1 + x.pct_change().fillna(0).where(~on_, r)).cumprod())}")
open('engine/reports/wheel_combo_rsi30.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[1:]))

# per episode (A+D+H, best no-liquidation stack): which episodes and names carry the oversold gain; Sharpe with each episode dropped (wheel kept there)
x = e + rows['A+D+H']; w = x.pct_change().fillna(0); o3 = ALT['3 most oversold (own RSI)']
on = (RSI < 30).shift(1, fill_value=False).reindex(e.index, fill_value=False); on.iloc[0] = False; g = (on != on.shift(fill_value=False)).cumsum()
sh = lambda r: r.iloc[1:].mean() / r.iloc[1:].std() * 252 ** .5          # day 1 has no prior equity, as in st()
EP = []
for _, ix in on[on].groupby(g[on]).groups.items():
    names = sorted(TOP.iloc[e.index.get_loc(ix[0]) - 1], key=lambda t: RS.iloc[e.index.get_loc(ix[0]) - 1][t])[:3]
    keep = ~on.copy(); keep[ix] = True
    EP.append(dict(start=ix[0].date(), days=len(ix), names=' '.join(names), wheel=(1 + w[ix]).prod() - 1, QQQ=(1 + q[ix]).prod() - 1, oversold=(1 + o3[ix]).prod() - 1,
                   sharpe_without=sh(w.where(keep, o3))))
EP = pd.DataFrame(EP); EP['edge_vs_QQQ'] = EP.oversold - EP.QQQ
out += ['', f"Episodes, A+D+H (Sharpe all with hold 3 most oversold {sh(w.where(~on, o3)):.2f}, hold QQQ {sh(w.where(~on, q)):.2f}, none {sh(w):.2f})",
        EP.to_string(index=False, float_format=lambda v: f"{v:.4f}"),
        f"oversold beats QQQ in {(EP.edge_vs_QQQ > 0).sum()}/{len(EP)}; edge sum {EP.edge_vs_QQQ.sum():+.4f}, without the best episode {EP.edge_vs_QQQ.sum() - EP.edge_vs_QQQ.max():+.4f}"]
open('engine/reports/wheel_combo_rsi30.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[-4:]))

# where the longer holds' drawdown comes from (A+D+H): DD peak/trough and the hold episodes inside it vs the wheel over the same sessions
for a in ('3 most oversold, fixed per episode', '3 most oversold, fixed, 5 sessions', '3 most oversold, fixed, until QQQ RSI > 40', '3 most oversold, fixed, until QQQ RSI > 50'):
    r, h = ALT[a]; y = x.iloc[0] * (1 + w.where(~h, r)).cumprod(); dd = y / y.cummax() - 1; tr = dd.idxmin(); pk = y[:tr].idxmax()
    gh = (h != h.shift(fill_value=False)).cumsum()
    eps = [(ix[0].date(), ix[-1].date(), len(ix), (1 + r[ix]).prod() - 1, (1 + w[ix]).prod() - 1) for _, ix in h[h].groupby(gh[h]).groups.items() if ix[-1] >= pk and ix[0] <= tr]
    out += ['', f"{a}: max DD {dd.min():.2%}, peak {pk.date()} trough {tr.date()}, in DD {(1 + w.where(~h, r)[pk:tr].iloc[1:].where(h[pk:tr].iloc[1:], 0)).prod() - 1:+.2%} from the stocks, "
            f"{(1 + w.where(~h, r)[pk:tr].iloc[1:].where(~h[pk:tr].iloc[1:], 0)).prod() - 1:+.2%} from the wheel"] + [f"  hold {s} to {t} ({n} sessions): stocks {b:+.2%}, wheel same days {c:+.2%}" for s, t, n, b, c in eps]
open('engine/reports/wheel_combo_rsi30.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[out.index('', -40):]))
print(pd.DataFrame({'QQQ': q, 'stocks (fixed, 5 sessions)': ALT['3 most oversold, fixed, 5 sessions'][0], 'wheel A+D+H': w, 'QQQ RSI': RSI_})['2020-03-11':'2020-03-20'].round(4).to_string())

# parked idea, see RESEARCH_LOG "PARKED: green DD + RSI crosses its MA". Needs top10_pit.py run first.
"""Standalone one-name dip strategy (no options): the whole account sits in the single top-10 US stock by market cap that is
>= X% below its all-time high with a green DD score (> 0), picking the deepest dip; sold the session after it closes within
1% of its high, then the next pick; T-bills when nothing qualifies -> engine/reports/one_dip.html"""
import dataclasses, html, json, sys, pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
# top 10 US-listed stocks by market cap each session, point in time (close x latest reported shares): engine/reports/top10_pit.py
TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_pit.json')).items()}
import os
FXF = 'engine/.cache/tv/FX_IDC_USDCAD_D.json'   # CAD per USD (tv FX_IDC:USDCAD)
FX = pd.DataFrame(json.load(open(FXF))['bars']).set_index('date').close.rename(index=pd.Timestamp) if os.path.exists(FXF) else data.fred('DEXCAUS').dropna()   # no tv cache: FRED noon rate
CAD = float(sys.argv[1]) if len(sys.argv) > 1 else 300_000   # account in CAD, converted to USD at the last rate
CAP, XS, X = CAD / FX.iloc[-1], (20, 25, 30), 30
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))   # final wheel: earnings skip
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused (SPCX): bars after the last gap
B = {k: fresh(data.bars(k, start='2016-12-01')) for k in sorted({k for v in TOP.values() for k in v})}
spy = data.bars('SPY', start='2016-12-01').adj_close
DD = {k: ind.independent(b.adj_close, spy, Config().stock).isortino for k, b in B.items()}   # DD score vs SPY, as on QQQ
bh = bt.t['QQQ'].ind.adj.reindex(sess); bh = bh / bh.iloc[0] * CAP
O = pd.DataFrame({k: (1 - b.adj_close / b.adj_close.cummax()) * 100 for k, b in B.items()}).reindex(sess).ffill()
D, C = pd.DataFrame(DD).reindex(sess).ffill(), pd.DataFrame({k: b.close for k, b in B.items()}).reindex(sess).ffill()
R = pd.DataFrame({k: b.adj_close.pct_change() for k, b in B.items()}).reindex(sess).fillna(0)

def run(N, X, P, cost=0.0, stop=None):   # whole account in one top-10 name: enter on N, the highest P among them, exit on X (bool / score frames); cost per side as a fraction; stop: trailing stop off the close high since entry
    cur, pos, trades, pk, out = None, [], [], 0, {}
    for i, d in enumerate(sess):
        was = cur
        if cur and X.at[d, cur]: cur = None
        if cur and stop:
            pk = max(pk, A.at[d, cur])
            if A.at[d, cur] < pk * (1 - stop): out[cur], cur = i + 10, None   # stopped name barred for 10 sessions, else the entry window buys it straight back
        if not cur:
            c = {k: P.at[d, k] for k in TOP.get(d, ()) if k in O and N.at[d, k] and out.get(k, 0) <= i}
            cur = max(c, key=c.get) if c else None
            pk = A.at[d, cur] if cur else 0
        if cur != was:   # signal on the close, fill at the next session's close
            f = sess[min(i + 1, len(sess) - 1)]
            trades += [dict(tk=k, side=sd, date=f, px=C.at[f, k], off=O.at[d, k], dd=D.at[d, k]) for k, sd in ((was, 'sell'), (cur, 'buy')) if k]
        pos.append(cur)
    h = pd.Series(pos, sess).shift(2)
    r = pd.Series([R.at[d, k] if isinstance(k, str) else tb[d] for d, k in h.items()], sess)
    q = h.fillna(''); r -= cost * (q != q.shift().fillna('')) * ((q != '').astype(int) + (q.shift().fillna('') != '').astype(int))   # sides traded that day
    return CAP * (1 + r).cumprod(), h, pd.DataFrame(trades)

def runn(N, X, P, n, cost=0.0, stop=None):   # same rule over n equal slots: each free slot takes the best qualifying name not held, empty slots in T-bills
    # shortcut: slots rebalanced to 1/n daily, so a winner doesn't grow its weight; fine for comparing drawdowns
    held, pos, pk, out = {}, [], {}, {}
    for i, d in enumerate(sess):
        for k in [k for k in held if X.at[d, k] or stop and A.at[d, k] < (pk.__setitem__(k, max(pk[k], A.at[d, k])) or pk[k]) * (1 - stop)]:
            if not X.at[d, k]: out[k] = i + 10   # stopped name barred for 10 sessions
            del held[k]
        c = sorted((k for k in TOP.get(d, ()) if k in O and k not in held and N.at[d, k] and out.get(k, 0) <= i), key=lambda k: -P.at[d, k])
        for k in c[:n - len(held)]: held[k] = 1; pk[k] = A.at[d, k]
        pos.append(frozenset(held))
    h = pd.Series(pos, sess).shift(2)
    hs = [x if isinstance(x, frozenset) else frozenset() for x in h]
    r = pd.Series([(sum(R.at[d, k] for k in x) + (n - len(x)) * tb[d]) / n for d, x in zip(sess, hs)], sess)
    r -= cost / n * pd.Series([len(x ^ y) for x, y in zip(hs, [frozenset()] + hs[:-1])], sess)   # sides traded that day
    return CAP * (1 + r).cumprod(), pd.Series(pos, sess), pd.DataFrame()   # second: names held after each close's signals

AF = pd.DataFrame({k: b.adj_close for k, b in B.items()}).ffill()   # full history since 2016-12: indicator warmup before 2020-03
A = AF.reindex(sess).ffill()
RSIF = AF.apply(ind.rsi)
RSI, EM = RSIF.reindex(sess), AF.apply(lambda a: ind.ema(a.dropna(), 50)).reindex(sess)
up = lambda a, b: (a > b) & (a.shift(1) <= getattr(b, 'shift', lambda n: b)(1))   # crosses up
G, ATH = D > 0, O <= 1
V = {f'deepest dip >= {x}% with green DD': ((O >= x) & G, ATH, O) for x in (20, 25, 30, 35, 40)}
V['deepest dip >= 30%, no DD filter'] = (O >= 30, ATH, O)
dn = lambda a, b: up(-a, -b)   # crosses down
for en, m, x, st in (('RSI crosses up through 50', up(RSI, 50), dn(RSI, 50), RSI < 50), ('price crosses up through EMA50', up(A, EM), dn(A, EM), A < EM),
                     ('either cross', up(RSI, 50) | up(A, EM), dn(RSI, 50) | dn(A, EM), (RSI < 50) | (A < EM))):
    V[f'green DD + {en} -> red DD + cross down'] = (G & m, ~G & x, D)
    V[f'green DD + {en} -> red DD + below'] = (G & m, ~G & st, D)
RM = RSIF.rolling(14).mean().reindex(sess)   # RSI's moving average (TradingView default: SMA 14)
V['green DD + RSI crosses up through 50 -> RSI crosses down its MA'] = (G & up(RSI, 50), dn(RSI, RM), D)
V['green DD + RSI crosses up through 50 -> red DD + RSI crosses down its MA'] = (G & up(RSI, 50), ~G & dn(RSI, RM), D)
V['green DD + RSI crosses up through 50 -> RSI under its MA'] = (G & up(RSI, 50), RSI < RM, D)
for en, m in (('RSI crosses up its MA', up(RSI, RM)), ('RSI crosses up its MA under 50', up(RSI, RM) & (RSI < 50))):
    V[f'green DD + {en} -> red DD + RSI crosses down its MA'] = (G & m, ~G & dn(RSI, RM), D)
    V[f'green DD + {en} -> RSI crosses down its MA'] = (G & m, dn(RSI, RM), D)
    V[f'green DD + {en} -> red DD + RSI crosses down through 50'] = (G & m, ~G & dn(RSI, 50), D)
ADX = pd.DataFrame({k: ind.dmi(b.adj_high, b.adj_low, b.adj_close).adx for k, b in B.items()}).reindex(sess).ffill()
ER = (A - A.shift(20)).abs() / A.diff().abs().rolling(20).sum()   # Kaufman efficiency ratio: 1 = straight line, 0 = chop
SIDE = {'ADX > 20': ADX > 20, 'ADX > 25': ADX > 25, 'efficiency ratio 20d > 0.3': ER > 0.3, 'above a rising EMA50': (A > EM) & (EM > EM.shift(10))}
for f, m in SIDE.items():   # sideways filters on the MA-cross entry
    V[f'green DD + RSI crosses up its MA + {f} -> red DD + RSI crosses down its MA'] = (G & up(RSI, RM) & m, ~G & dn(RSI, RM), D)
    V[f'green DD + RSI crosses up its MA + {f} -> RSI crosses down its MA'] = (G & up(RSI, RM) & m, dn(RSI, RM), D)
PK, X0 = 'green DD + RSI crosses up its MA -> red DD + RSI crosses down its MA', ~G & dn(RSI, RM)   # the parked rule
for k in (3, 5, 10):   # green DD within k sessions of the cross: before (DD green at some point in the last k days, green or not today) / after (cross in the last k days, RSI still above its MA, DD green today)
    V[f'green DD in the {k} days before + RSI crosses up its MA -> parked exit'] = (G.astype(int).rolling(k, min_periods=1).max().astype(bool) & up(RSI, RM), X0, D)
    V[f'RSI crossed up its MA in the last {k} days, still above, green DD -> parked exit'] = (up(RSI, RM).astype(int).rolling(k, min_periods=1).max().astype(bool) & (RSI > RM) & G, X0, D)
for f, m in (('ADX < 20', ADX < 20), ('ADX < 25', ADX < 25), ('ADX falling', ADX < ADX.shift(5))):   # ADX on the exit: also exit on a plain RSI cross down when the trend is weak
    V[f'parked entry -> red DD + RSI crosses down its MA, or RSI crosses down its MA + {f}'] = (G & up(RSI, RM), X0 | (dn(RSI, RM) & m), D)
    V[f'parked entry -> red DD + RSI crosses down its MA + {f}'] = (G & up(RSI, RM), X0 & m, D)
W3 = 'RSI crossed up its MA in the last 3 days, still above, green DD -> parked exit'
spy_up = pd.DataFrame({k: bt.regime.reindex(sess).isin(['bull', 'strong_bull', 'sideways']) for k in A})   # SPY above its EMA200
for k in (3, 5):   # drawdown cuts on the k-day window entry
    N_ = up(RSI, RM).astype(int).rolling(k, min_periods=1).max().astype(bool) & (RSI > RM) & G
    V[f'{k}-day window + SPY above EMA200 at entry -> parked exit'] = (N_ & spy_up, X0, D)
    V[f'{k}-day window + SPY above EMA200 at entry -> parked exit, or SPY below EMA200'] = (N_ & spy_up, X0 | ~spy_up, D)
    V[f'{k}-day window -> red DD alone'] = (N_, ~G, D)
runs = {k: run(*v) for k, v in V.items()}
for k in (3, 5):
    for st in (0.10, 0.15, 0.20):
        runs[f'{k}-day window -> parked exit, {st:.0%} trailing stop'] = run(*V[W3.replace('3 days', f'{k} days')], stop=st)
for k in (3, 5):   # split across the top n qualifying names instead of one
    for n in (2, 3):
        for st in (None, 0.15):
            runs[f'{k}-day window -> parked exit, top {n} names' + (f', {st:.0%} trailing stop' if st else '')] = runn(*V[W3.replace('3 days', f'{k} days')], n, stop=st)
        runs[f'{k}-day window -> parked exit, top {n} names @ 10 bps a side'] = runn(*V[W3.replace('3 days', f'{k} days')], n, 10 / 1e4)
for n in (2, 3): runs[f'{PK}, top {n} names'] = runn(*V[PK], n)
E3, H3, _ = runs[W3]; dd3 = E3 / E3.cummax() - 1; lo = dd3.idxmin(); hi = E3[:lo].idxmax()   # where the -48.7% comes from
print('3-day window max dd', f'{dd3.min():.1%}', hi.date(), '->', lo.date(), 'held:', H3[hi:lo].dropna().value_counts().to_dict(), 'T-bill days:', H3[hi:lo].isna().sum())
for bps in (5, 10, 25):   # trading costs per side (commission + spread + slippage)
    runs[f'{PK} @ {bps} bps a side'] = run(*V[PK], bps / 1e4)
# parked rule on the wheel's idle cash (not securing a put) instead of T-bills. shortcut: sleeve P&L is added, not fed back into the wheel's cash
idle = pd.Series(e.attrs['idle']).reindex(sess).ffill().fillna(0)
for k in (PK, f'{PK} @ 10 bps a side'):
    rs = runs[k][0].pct_change().fillna(0)
    runs[f'QQQ wheel, idle cash in: {k}'] = (e + (idle.shift(1).fillna(0) * (rs - tb)).cumsum(), None, pd.DataFrame())
BEST = sys.argv[2] if len(sys.argv) > 2 else 'deepest dip >= 30% with green DD'; E, Hd, T = runs[BEST]
_tmp = str('engine/.cache/one_name_eq.parquet') + ".tmp"
E.to_frame('eq').to_parquet(_tmp)   # for the wheel sleeve test (wheel_ideas.py)
os.replace(_tmp, 'engine/.cache/one_name_eq.parquet')
EV = {**{k: r[0] for k, r in runs.items()}, 'QQQ wheel + T-bills (options strategy)': e, 'QQQ buy-hold': bh}
S = {k: stats(v) for k, v in EV.items()}
for k, s in S.items(): print(f"{k:58} cagr {s['cagr'] * 100:6.2f} sharpe {s['sharpe']:.2f} max dd {s['max_dd'] * 100:6.2f}")
fx = FX.reindex(sess).ffill().bfill(); SC = {k: stats(EV[k] * fx) for k in (BEST, 'QQQ wheel + T-bills (options strategy)', 'QQQ buy-hold')}
cadline = '; '.join(f"{k} CAGR {s['cagr'] * 100:.1f}%, max drawdown {s['max_dd'] * 100:.1f}%" for k, s in SC.items())
yr = lambda v: v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100
Y_ = pd.DataFrame({'one-name dip': yr(E), 'QQQ wheel': yr(e), 'QQQ buy-hold': yr(bh)})
rt, op = [], None
for t in T.itertuples():
    if t.side == 'buy': op = t
    else: rt.append([t.tk, op.date.date(), f'{op.px:.2f}', f'{op.off:.1f}%', f'{op.dd:+.2f}', t.date.date(), f'{t.px:.2f}',
                     f"{(B[t.tk].adj_close[t.date] / B[t.tk].adj_close[op.date] - 1) * 100:+.1f}%", (t.date - op.date).days]); op = None
d = sess[-1]
if op is not None:
    rt.append([op.tk, op.date.date(), f'{op.px:.2f}', f'{op.off:.1f}%', f'{op.dd:+.2f}', 'open', f'{C.at[d, op.tk]:.2f}',
               f"{(B[op.tk].adj_close[d] / B[op.tk].adj_close[op.date] - 1) * 100:+.1f}%", (d - op.date).days])
hold = op.tk if op is not None else None
now = [[k, f'{C.at[d, k]:.2f}', f'{O.at[d, k]:.1f}%', f'{D.at[d, k]:+.2f}', 'HOLD' if k == hold else 'candidate' if O.at[d, k] >= 30 and D.at[d, k] > 0 else '-']
       for k in sorted(TOP[max(TOP)], key=lambda k: -O.at[d, k])]

import math
def svg(series, w=1000, h=360, pad=50):
    lo = math.log(min(s.min() for s in series.values())); hi = math.log(max(s.max() for s in series.values()))
    X_ = lambda i: pad + i / (len(sess) - 1) * (w - 2 * pad); Y = lambda v: h - pad - (math.log(v) - lo) / (hi - lo) * (h - 2 * pad)
    col = ['#888', '#2a7', '#e60', '#c22', '#36c']; out = []
    for j, (name, s) in enumerate(series.items()):
        out.append(f'<polyline fill="none" stroke="{col[j]}" stroke-width="1.6" points="' + ' '.join(f'{X_(i):.1f},{Y(v):.1f}' for i, v in enumerate(s.values)) + '"/>')
        out.append(f'<text x="{pad + 10}" y="{20 + 16 * j}" fill="{col[j]}" font-size="13">{html.escape(name)}: ${s.iloc[-1]:,.0f}</text>')
    for v in (3e5, 5e5, 1e6, 2e6):
        if lo <= math.log(v) <= hi: out.append(f'<line x1="{pad}" x2="{w - pad}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#ddd"/><text x="4" y="{Y(v) + 4:.1f}" font-size="11" fill="#666">${v / 1e3:,.0f}k</text>')
    for y in range(2020, 2027):
        i = sess.searchsorted(pd.Timestamp(f'{y}-01-01'))
        if 0 < i < len(sess): out.append(f'<line x1="{X_(i):.1f}" x2="{X_(i):.1f}" y1="{pad}" y2="{h - pad}" stroke="#eee"/><text x="{X_(i) - 14:.1f}" y="{h - pad + 16}" font-size="11" fill="#666">{y}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(out)}</svg>'
tbl = lambda head, rows: '<table><tr>' + ''.join(f'<th>{c}</th>' for c in head) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{html.escape(str(c))}</td>' for c in r) + '</tr>' for r in rows) + '</table>'
inv = Hd.notna().mean() * 100
page = f"""<!doctype html><meta charset="utf-8"><title>One-name dip strategy</title>
<style>body{{font:14px system-ui,sans-serif;max-width:1050px;margin:20px auto;color:#222}}table{{border-collapse:collapse;margin:8px 0 18px}}td,th{{border:1px solid #ddd;padding:3px 8px;text-align:right}}th{{background:#f4f4f4}}td:first-child{{text-align:left}}.n{{color:#666;font-size:12px}}</style>
<h2>One-name dip strategy: deepest top-10 dip with a green DD score (${CAD:,.0f} CAD = ${CAP:,.0f} USD, 2020-03 to {d.date()})</h2>
<p><b>Rule.</b> Every close, look at the top 10 US-listed stocks by market cap that day (point in time: close x shares from the latest quarterly report available, ADRs and new listings included, names with under $200M median daily volume left out). If nothing is held, buy the one furthest below its
all-time high among those at least 30% below it <i>and</i> with a DD score above 0 (the same DD score vs SPY used on QQQ: rolling
Sortino of the stock's beta-adjusted returns net of SPY, with a drawdown penalty). The whole account goes into it. Sell when it closes
within 1% of its all-time high, then pick again. Nothing qualifies: T-bills. No options. Signals on the close, fills at the next close.</p>
{svg({BEST: E, 'QQQ wheel + T-bills (options strategy)': e, 'QQQ buy-hold': bh})}
{tbl(['strategy', 'CAGR %', 'Sharpe', 'max drawdown %', 'end value $'], [[k, f"{s['cagr'] * 100:.1f}", f"{s['sharpe']:.2f}", f"{s['max_dd'] * 100:.1f}", f"{EV[k].iloc[-1]:,.0f}"] for k, s in S.items()])}
<p>In CAD: {cadline}. Invested in a stock {inv:.0f}% of sessions, otherwise T-bills.</p>
<h3>Year by year (%)</h3>
{tbl(['year', *Y_.columns], [[y, *(f'{v:+.1f}' for v in r)] for y, r in Y_.iterrows()])}
<h3>Monday (signals on the {d.date()} close)</h3>
<p>{f"Hold <b>{hold}</b>: the whole ${CAP:,.0f} = {int(CAP // C.at[d, hold])} shares at {C.at[d, hold]:.2f}, until it closes within 1% of its high." if hold else "Nothing held: T-bills."}</p>
{tbl(['name (top 10 now)', 'close', 'off ATH', 'DD score', 'status'], now)}
<h3>Trades ({len(rt)})</h3>
{tbl(['name', 'bought', 'price', 'off ATH at signal', 'DD at signal', 'sold', 'price', 'return', 'days'], rt)}
<p class="n">Caveats: only {len(rt)} trades, so one bad pick changes the result; see the 20-40% thresholds in the table for how sensitive it is.
Top-10 membership is recomputed every session from reported shares (no hindsight). All-time highs since 2016-12.
Prices split-adjusted, dividends excluded (adj_close is split-adjusted only). One stock carries the whole account: a name that never recovers its high is held indefinitely.</p>"""
_aw_tmp = str('engine/reports/one_dip.html') + ".tmp"
open(_aw_tmp, 'w').write(page)
os.replace(_aw_tmp, 'engine/reports/one_dip.html')
print('wrote engine/reports/one_dip.html; hold', hold)
for k in (PK + ', top 2 names', PK + ', top 3 names', '3-day window -> parked exit, top 2 names', '3-day window -> parked exit, top 3 names', 'QQQ wheel + T-bills (options strategy)'):   # year by year: is the split's gain spread out or one year?
    print(k[:60], yr(EV[k]).round(1).to_dict())
# walk-forward: pick on 2020-03..2023 by Sharpe among every variant above, then see 2024..now (the variants were designed on the full period, so this is optimistic)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
WF = pd.DataFrame({k: {**{f'is {m}': stats(v[IS])[m] for m in ('cagr', 'sharpe', 'max_dd')}, **{f'oos {m}': stats(v[OOS])[m] for m in ('cagr', 'sharpe', 'max_dd')}}
                   for k, v in EV.items() if not k.startswith('QQQ')}).T.sort_values('is sharpe', ascending=False)
WF['oos rank'] = WF['oos sharpe'].rank(ascending=False).astype(int)
print('walk-forward, top 8 by in-sample Sharpe of', len(WF)); print(WF.head(8).round(2).to_string())
print('rank corr in vs out of sample', round(WF['is sharpe'].rank().corr(WF['oos sharpe'].rank()), 2))
for k in ('QQQ wheel + T-bills (options strategy)', '3-day window -> parked exit, top 3 names'):
    print(k[:45], 'is', {m: round(stats(EV[k][IS])[m], 3) for m in ('cagr', 'sharpe', 'max_dd')}, 'oos', {m: round(stats(EV[k][OOS])[m], 3) for m in ('cagr', 'sharpe', 'max_dd')})
# mix with the wheel. shortcut: weights reset daily (no drift, no rebalance cost)
rw, rx = e.pct_change().fillna(0), EV['3-day window -> parked exit, top 3 names @ 10 bps a side'].pct_change().fillna(0)
print('daily return corr wheel vs 3-day top 3', round(rw.corr(rx), 2))
for w in (0.3, 0.5, 0.7):
    m = CAP * (1 + (1 - w) * rw + w * rx).cumprod(); s_ = stats(m)
    print(f'mix {w:.0%} 3-day top 3 (10 bps) / {1 - w:.0%} wheel', f"cagr {s_['cagr'] * 100:6.2f} sharpe {s_['sharpe']:.2f} max dd {s_['max_dd'] * 100:6.2f}", 'oos', {k_: round(v_, 3) for k_, v_ in stats(m[OOS]).items() if k_ in ('cagr', 'sharpe', 'max_dd')}, yr(m).round(1).to_dict())
# same mixes with real capital: two separate accounts, never rebalanced (the wheel sim takes no cash in or out); wheel trades whole contracts on its own share
for w in (0.3, 0.5):
    ew, _ = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=(1 - w) * CAP, puts=~earnings_block(bt.sessions))
    m = ew.reindex(sess).ffill() + w * EV['3-day window -> parked exit, top 3 names @ 10 bps a side']; s_ = stats(m); sw = stats(ew)
    print(f'real-capital mix {w:.0%} / {1 - w:.0%}, no rebalance', f"cagr {s_['cagr'] * 100:6.2f} sharpe {s_['sharpe']:.2f} max dd {s_['max_dd'] * 100:6.2f}",
          'oos', {k_: round(float(v_), 3) for k_, v_ in stats(m[OOS]).items() if k_ in ('cagr', 'sharpe', 'max_dd')}, f"wheel alone on ${(1 - w) * CAP:,.0f}: cagr {sw['cagr'] * 100:.2f} sharpe {sw['sharpe']:.2f}",
          f'end weight in the strategy {w * EV["3-day window -> parked exit, top 3 names @ 10 bps a side"].iloc[-1] / m.iloc[-1]:.0%}', yr(m).round(1).to_dict())
# yearly reset to the target weights: one wheel run per calendar year on its share of the account at the year's first session.
# shortcut: each yearly wheel starts flat, so shares/shorts held over New Year are closed at the last close and reopened (no extra spread or tax counted)
rx = EV['3-day window -> parked exit, top 3 names @ 10 bps a side'].pct_change().fillna(0)
for w in (0.3, 0.5):
    tot, parts = CAP, []
    for y in sorted(set(sess.year)):
        ys = sess[sess.year == y]
        by = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), str(ys[0].date()), str(ys[-1].date()))
        ew, _ = wheel(by, 'QQQ', rules(by, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=(1 - w) * tot, puts=~earnings_block(by.sessions))
        sx = w * tot * (1 + rx[ys].where(ys != ys[0], 0)).cumprod()   # strategy sleeve from the same start value
        parts.append(ew.reindex(ys).ffill() + sx); tot = parts[-1].iloc[-1]
    m = pd.concat(parts); s_ = stats(m)
    print(f'yearly-reset mix {w:.0%} / {1 - w:.0%}', f"cagr {s_['cagr'] * 100:6.2f} sharpe {s_['sharpe']:.2f} max dd {s_['max_dd'] * 100:6.2f}",
          'oos', {k_: round(float(v_), 3) for k_, v_ in stats(m[OOS]).items() if k_ in ('cagr', 'sharpe', 'max_dd')}, yr(m).round(1).to_dict())
tot, parts = CAP, []   # control: the wheel alone, also restarted every year, to separate the restart effect from the mix
for y in sorted(set(sess.year)):
    ys = sess[sess.year == y]; by = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), str(ys[0].date()), str(ys[-1].date()))
    ew, _ = wheel(by, 'QQQ', rules(by, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=tot, puts=~earnings_block(by.sessions)); parts.append(ew.reindex(ys).ffill()); tot = parts[-1].iloc[-1]
s_ = stats(pd.concat(parts)); print('wheel alone, restarted yearly', f"cagr {s_['cagr'] * 100:6.2f} sharpe {s_['sharpe']:.2f} max dd {s_['max_dd'] * 100:6.2f}")
P3 = runs['3-day window -> parked exit, top 3 names'][1]; d = sess[-1]   # live picks for the 30% sleeve: names to hold after the last close, 1/3 of the sleeve each
print('top-3 sleeve on', d.date(), {k: dict(close=round(C.at[d, k], 2), dd=round(D.at[d, k], 2), rsi=round(RSI.at[d, k], 1), rsi_ma=round(RM.at[d, k], 1)) for k in sorted(P3.iloc[-1])}, 'empty slots:', 3 - len(P3.iloc[-1]))
print('changes in the last 10 sessions:', [(x.date(), sorted(P3[x] - P3.shift(1)[x]), sorted(P3.shift(1)[x] - P3[x])) for x in sess[-10:] if isinstance(P3.shift(1)[x], frozenset) and P3[x] != P3.shift(1)[x]])
# crash switch: 100% in the top-3 sleeve while SPY is >= X% below its high, back to 30 / 70 when SPY is back within X/2 of it.
# shortcut: daily-reset weights (the wheel sim can't be resized mid-run); fine to compare against the 30 / 70 daily-reset row
sdd = (1 - spy / spy.cummax()).reindex(sess).ffill() * 100
print('SPY max drawdown in the backtest', round(sdd.max(), 1), 'on', sdd.idxmax().date(), '| 2022 max', round(sdd['2022'].max(), 1))
for x in (10, 15, 20, 25, 30):
    on, st = [], False
    for v in sdd: st = v >= x if not st else v > x / 2; on.append(st)
    wt = pd.Series(on, sess).shift(2, fill_value=False).map({True: 1.0, False: 0.3})   # signal on the close, fill at the next close
    m = CAP * (1 + (1 - wt) * rw + wt * rx).cumprod(); s_ = stats(m)
    print(f'crash switch at SPY -{x}%', f"cagr {s_['cagr'] * 100:6.2f} sharpe {s_['sharpe']:.2f} max dd {s_['max_dd'] * 100:6.2f}", f'days 100% stock {int((wt == 1).sum())}', yr(m).round(1).to_dict())
# top-3 sleeve on the final wheel's idle cash only (cash not securing a put), T-bills otherwise. shortcut: sleeve P&L added, not fed back into the wheel's cash
idle = pd.Series(e.attrs['idle']).reindex(sess).ffill().fillna(0).clip(lower=0)
print('wheel idle cash share of equity: mean', f'{(idle / e.reindex(sess)).mean():.0%}', 'median', f'{(idle / e.reindex(sess)).median():.0%}')
rs = EV['3-day window -> parked exit, top 3 names @ 10 bps a side'].pct_change().fillna(0)
m = e.reindex(sess) + (idle.shift(1).fillna(0) * (rs - tb)).cumsum()
print('wheel + top-3 on idle cash:', {k: round(v * 100, 2) for k, v in stats(m).items()}, yr(m).round(1).to_dict())
print('wheel alone:              ', {k: round(v * 100, 2) for k, v in stats(e.reindex(sess)).items()}, yr(e.reindex(sess)).round(1).to_dict())
# better sleeve criteria, judged by the 30/70 mix with the wheel (daily reset), not the sleeve alone; pick on IS, check OOS
N3 = up(RSI, RM).astype(int).rolling(3, min_periods=1).max().astype(bool) & (RSI > RM) & G
rq = bh.pct_change().fillna(0)
MOM = A.shift(21) / A.shift(252) - 1   # 12-1 month momentum
CQ = R.apply(lambda c: c.rolling(60).corr(rq))   # 60-day corr to QQQ
VOL = R.rolling(20).std()
qup = pd.DataFrame({k: bh > bh.rolling(200).mean() for k in A})   # QQQ above its SMA200
SV = {'base: rank DD': (N3, X0, D), 'rank 12-1 momentum': (N3, X0, MOM), 'rank lowest corr to QQQ': (N3, X0, -CQ),
      'rank lowest 20d vol': (N3, X0, -VOL), 'corr to QQQ < 0.6, rank DD': (N3 & (CQ < 0.6), X0, D),
      'QQQ > SMA200 gate': (N3 & qup, X0, D), 'QQQ > SMA200 gate, exit when QQQ < SMA200': (N3 & qup, X0 | ~qup, D),
      'exit on red DD alone': (N3, ~G, D), 'rank DD, exit on red DD or RSI < MA': (N3, ~G | (RSI < RM), D)}
ms = lambda r_: CAP * (1 + 0.7 * rw.reindex(sess).fillna(0) + 0.3 * r_).cumprod()
f_ = lambda s_: f"{s_['cagr'] * 100:6.2f} / {s_['sharpe']:.2f} / {s_['max_dd'] * 100:6.2f}"
print('30/70 mix vs wheel  [all | IS <=2023 | OOS 2024+]  wheel alone:', f_(stats(e.reindex(sess))), '|', f_(stats(e.reindex(sess)[IS])), '|', f_(stats(e.reindex(sess)[OOS])))
for k, (n_, x_, p_) in SV.items():
    eq = runn(n_, x_, p_, 3, cost=0.001)[0]; m = ms(eq.pct_change().fillna(0))
    print(f'{k:45s} sleeve {f_(stats(eq))}  mix {f_(stats(m))} | {f_(stats(m[IS]))} | {f_(stats(m[OOS]))}  mix 2022 {yr(m).get(2022, 0):5.1f}  corr {eq.pct_change().corr(rw.reindex(sess)):.2f}')

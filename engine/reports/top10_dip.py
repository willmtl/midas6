"""Final QQQ wheel at $300k + the cash the puts don't secure in a dip sleeve of the top 10 US stocks by market cap:
buy a top-10 name the session after it closes >= X% below its all-time high (adj closes since 2016-12), sell the session
after it closes within 1% of the high; the idle cash is split equally over the names held, T-bills when none
-> engine/reports/top10_dip.html"""
import os
import dataclasses, html, json, sys, pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
# top 10 US-listed stocks by market cap each session, point in time (close x latest reported shares): engine/reports/top10_pit.py
TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_pit.json')).items()}
FX = pd.DataFrame(json.load(open('engine/.cache/tv/FX_IDC_USDCAD_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp)   # CAD per USD (tv FX_IDC:USDCAD)
CAD = float(sys.argv[1]) if len(sys.argv) > 1 else 300_000   # account in CAD, converted to USD at the last rate
CAP, XS, X = CAD / FX.iloc[-1], (20, 25, 30), 30
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP)
idle = pd.Series(e.attrs['idle']).reindex(sess).ffill()
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused (SPCX): bars after the last gap
B = {k: fresh(data.bars(k, start='2016-12-01')) for k in sorted({k for v in TOP.values() for k in v})}
spy = data.bars('SPY', start='2016-12-01').adj_close
DD = {k: ind.independent(b.adj_close, spy, Config().stock).isortino for k, b in B.items()}   # DD score vs SPY, as on QQQ

def sleeve(x, buy=lambda dd: True, sell=lambda off, dd, up, g=0, dn=0: off <= 1):   # up: DD went > 0 since the buy; g: % over the pre-dip high; dn: % under the peak since the buy
    held, trades = {}, []
    for k, b in B.items():
        a, c, s = b.adj_close, b.close, DD[k]; off = (1 - a / a.cummax()) * 100; inn, up, pos = False, False, []
        for d in off.index:
            was = inn
            if not inn: inn = off[d] >= x and buy(s[d]) and k in TOP.get(d, ()) and d >= sess[0]; up = False; h0 = a.cummax()[d]; pk = a[d]
            else: up = up or s[d] > 0; pk = max(pk, a[d]); inn = not sell(off[d], s[d], up, (a[d] / h0 - 1) * 100, (1 - a[d] / pk) * 100)
            if inn != was:   # fill at the next session's close
                i = off.index.get_loc(d) + 1
                trades.append(dict(tk=k, side='buy' if inn else 'sell', signal=d, date=off.index[min(i, len(off) - 1)], px=c.iloc[min(i, len(off) - 1)], off=off[d]))   # last close: pending, fills next session
            pos.append(inn)
        held[k] = pd.Series(pos, off.index).shift(2, fill_value=False).reindex(sess).fillna(False)
    return pnl(held, trades)

def single(ok, score, sell):   # whole sleeve in one name: enter on ok(off, dd), the best score among them, exit on sell(off, dd)
    O = pd.DataFrame({k: (1 - b.adj_close / b.adj_close.cummax()) * 100 for k, b in B.items()}).reindex(sess).ffill()
    D, C = pd.DataFrame(DD).reindex(sess).ffill(), pd.DataFrame({k: b.close for k, b in B.items()}).reindex(sess).ffill()
    cur, pos, trades = None, [], []
    for i, d in enumerate(sess):
        was = cur
        if cur and sell(O.at[d, cur], D.at[d, cur]): cur = None
        if not cur:
            c = {k: score(O.at[d, k], D.at[d, k]) for k in TOP.get(d, ()) if k in O and ok(O.at[d, k], D.at[d, k])}
            cur = max(c, key=c.get) if c else None
        if cur != was:   # fill at the next session's close
            f = sess[min(i + 1, len(sess) - 1)]
            trades += [dict(tk=k, side=sd, signal=d, date=f, px=C.at[f, k], off=O.at[d, k]) for k, sd in ((was, 'sell'), (cur, 'buy')) if k]
        pos.append(cur)
    return pnl({k: pd.Series([q == k for q in pos], sess).shift(2, fill_value=False) for k in B}, trades)

def pnl(held, trades):
    H = pd.DataFrame(held); R = pd.DataFrame({k: b.adj_close.pct_change() for k, b in B.items()}).reindex(sess).fillna(0)
    n = H.sum(1); rs = (R * H).sum(1) / n.where(n > 0)          # shortcut: equal weight rebalanced daily; real fills keep the share counts
    rs = rs.fillna(tb)
    P, p = {}, 0.0
    for i, d in enumerate(sess):                                # sleeve P&L on top of the wheel (whose idle cash earns T-bills)
        if i: p = p * (1 + rs[d]) + idle.iloc[i - 1] * (rs[d] - tb[d])
        P[d] = p
    return e + pd.Series(P), H, n, pd.DataFrame(trades)

bh = bt.t['QQQ'].ind.adj.reindex(sess); bh = bh / bh.iloc[0] * CAP
up0 = lambda off, dd, up, g=0, dn=0: up and dd < 0
V = {'30% off -> back within 1% of ATH': (30,), '20% off -> back within 1% of ATH': (20,),
     '30% off -> 10% off ATH': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: off <= 10),
     '30% off -> DD falls under 0 after going above': (30, lambda dd: True, up0),
     '20% off -> DD falls under 0 after going above': (20, lambda dd: True, up0),
     '30% off and DD > 0 -> DD < 0': (30, lambda dd: dd > 0, lambda off, dd, up, g=0, dn=0: dd < 0),
     '20% off and DD > 0 -> DD < 0': (20, lambda dd: dd > 0, lambda off, dd, up, g=0, dn=0: dd < 0),
     '10% off and DD > 0 -> DD < 0': (10, lambda dd: dd > 0, lambda off, dd, up, g=0, dn=0: dd < 0),
     '30% off -> DD under 0 after going above, or within 1% of ATH': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: off <= 1 or (up and dd < 0)),
     '30% off -> 5% over the pre-dip high': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 5),
     '30% off -> 10% over the pre-dip high': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 10),
     '30% off -> 20% over the pre-dip high': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 20),
     '30% off -> 30% over the pre-dip high': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 30),
     '30% off -> back at the high, then a 5% drop from the peak': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 0 and dn >= 5),
     '30% off -> back at the high, then a 10% drop from the peak': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 0 and dn >= 10),
     '30% off -> back at the high, then a 15% drop from the peak': (30, lambda dd: True, lambda off, dd, up, g=0, dn=0: g >= 0 and dn >= 15),
     'no dip, DD > 0 -> DD < 0 (top-10 momentum)': (0, lambda dd: dd > 0, lambda off, dd, up, g=0, dn=0: dd < 0)}
O1 = {'one name, highest DD score (DD > 0) -> DD < 0': (lambda off, dd: dd > 0, lambda off, dd: dd, lambda off, dd: dd < 0)}
for m in (10, 20, 30):
    O1[f'one name, biggest dip >= {m}% with DD > 0 -> within 1% of ATH'] = (lambda off, dd, m=m: off >= m and dd > 0, lambda off, dd: off, lambda off, dd: off <= 1)
    O1[f'one name, biggest dip >= {m}% with DD > 0 -> DD < 0'] = (lambda off, dd, m=m: off >= m and dd > 0, lambda off, dd: off, lambda off, dd: dd < 0)
O1['one name, biggest dip >= 30% (no DD) -> within 1% of ATH'] = (lambda off, dd: off >= 30, lambda off, dd: off, lambda off, dd: off <= 1)
runs = {**{k: sleeve(*v) for k, v in V.items()}, **{k: single(*v) for k, v in O1.items()}}
BEST = sys.argv[2] if len(sys.argv) > 2 else max(runs, key=lambda k: stats(runs[k][0])['cagr'])
S = {'QQQ wheel + T-bills (final strategy)': stats(e), **{f'+ {k}': stats(r[0]) for k, r in runs.items()}, 'QQQ buy-hold': stats(bh)}
EV = {'QQQ wheel + T-bills (final strategy)': e, **{f'+ {k}': r[0] for k, r in runs.items()}, 'QQQ buy-hold': bh}
E, H, n, T = runs[BEST]
for k, s in S.items(): print(f"{k:66} cagr {s['cagr'] * 100:6.2f} sharpe {s['sharpe']:.2f} max dd {s['max_dd'] * 100:6.2f}")
fx = FX.reindex(sess).ffill().bfill(); SC = {k: stats(v * fx) for k, v in (('wheel + T-bills', e), (f'wheel + {BEST}', E), ('QQQ buy-hold', bh))}
for k, s in SC.items(): print(f"in CAD: {k:30} cagr {s['cagr'] * 100:6.2f} sharpe {s['sharpe']:.2f} max dd {s['max_dd'] * 100:6.2f}")
cadline = '; '.join(f"{k} CAGR {s['cagr'] * 100:.1f}%, max drawdown {s['max_dd'] * 100:.1f}%" for k, s in SC.items())

# round trips
rt, open_ = [], {}
for t in T.sort_values('date').itertuples():
    if t.side == 'buy': open_[t.tk] = t
    elif t.tk in open_:
        o = open_.pop(t.tk); rt.append([o.tk, o.date.date(), f'{o.px:.2f}', f'{o.off:.1f}%', t.date.date(), f'{t.px:.2f}',
                                          f"{(B[t.tk].adj_close[t.date] / B[t.tk].adj_close[o.date] - 1) * 100:+.1f}%", (t.date - o.date).days])
for k, o in open_.items():
    d = B[k].index[-1]; rt.append([k, o.date.date(), f'{o.px:.2f}', f'{o.off:.1f}%', 'open', f'{B[k].close[d]:.2f}',
                                   f"{(B[k].adj_close[d] / B[k].adj_close[o.date] - 1) * 100:+.1f}%", (d - o.date).days])
d = sess[-1]; k0 = round(bt.t['QQQ'].close[d] * 0.965); n_put = int(CAP // (k0 * 100)); idle_now = CAP - n_put * k0 * 100
now = []
for k in TOP[max(TOP)]:
    a, c = B[k].adj_close, B[k].close; off = (1 - a[d] / a.cummax()[d]) * 100; h = k in open_
    now.append([k, f'{c[d]:.2f}', f'{off:.1f}%', 'BUY / HOLD' if h else '-', f'DD {DD[k][d]:+.2f}'])
nh = sum(r[3] != '-' for r in now)
for r in now: r.append(f'{int(idle_now / nh // float(r[1]))}' if r[3] != '-' and nh else '')

# html (inline SVG, log scale)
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
inv = (idle.shift(1) * (n > 0)).reindex(sess)
page = f"""<!doctype html><meta charset="utf-8"><title>QQQ wheel + top-10 dip sleeve</title>
<style>body{{font:14px system-ui,sans-serif;max-width:1050px;margin:20px auto;color:#222}}table{{border-collapse:collapse;margin:8px 0 18px}}td,th{{border:1px solid #ddd;padding:3px 8px;text-align:right}}th{{background:#f4f4f4}}td:first-child{{text-align:left}}.n{{color:#666;font-size:12px}}</style>
<h2>QQQ wheel + dip sleeve on the top 10 by market cap (${CAD:,.0f} CAD = ${CAP:,.0f} USD, 2020-03 to {d.date()})</h2>
<p><b>Options (unchanged):</b> QQQ wheel, 0.20-delta 7-day puts when flat, 0.50-delta 7-day calls on the call signal (close under EMA50, DD score under 0, red day), early put roll, next-session fills.<br>
<b>Remaining capital</b> (cash not securing a put, plus everything earned by the sleeve): split equally over the top-10 names held under the sleeve rule, T-bills when none. Rule on the chart: <b>{html.escape(BEST)}</b> (DD = the same DD score vs SPY used on QQQ). A name is bought only while in the top 10 that day (point in time, from reported shares); signals on the close, fills at the next session's close. All rules tested are in the table.</p>
{svg({'QQQ wheel + T-bills': e, f'QQQ wheel + {BEST}': E, 'QQQ buy-hold': bh})}
{tbl(['strategy', 'CAGR %', 'Sharpe', 'max drawdown %', 'end value $'], [[k, f"{s['cagr'] * 100:.1f}", f"{s['sharpe']:.2f}", f"{s['max_dd'] * 100:.1f}", f"{EV[k].iloc[-1]:,.0f}"] for k, s in S.items()])}
<p>In CAD (USD values x USD/CAD each day; {CAD:,.0f} CAD = ${CAP:,.0f} USD at {FX.iloc[-1]:.4f}): {cadline}.</p>
<p class="n">Sleeve invested {(n > 0).mean() * 100:.0f}% of sessions, average {idle.mean():,.0f} of idle cash (puts are sized in whole contracts of ~$50-65k, so the leftover is usually $20-60k; while holding QQQ shares it is the cash left after assignment).</p>
<h3>Monday: what to hold (signals on the {d.date()} close)</h3>
<p>{n_put} QQQ puts near {k0} (0.20 delta, recheck Monday) secure ${n_put * k0 * 100:,.0f}; ${idle_now:,.0f} goes to the sleeve{f', ${idle_now / nh:,.0f} per name' if nh else ''}.</p>
{tbl(['name (top 10 now)', 'close', 'off ATH', 'action', 'DD score now', 'shares'], now)}
<h3>Sleeve trades ({html.escape(BEST)})</h3>
{tbl(['name', 'bought', 'price', 'off ATH at signal', 'sold', 'price', 'return', 'days'], sorted(rt, key=lambda r: str(r[1])))}
<p class="n">Caveats: top-10 membership is point in time, recomputed every session from reported shares. All-time highs since 2016-12. Equal weight rebalanced daily over the names held (real trades would only add or cut on entries and exits). Sleeve gains stay in the sleeve, not used for more puts. Prices are split-adjusted, dividends ignored.</p>"""
_tmp = str('engine/reports/top10_dip.html') + ".tmp"
open(_tmp, 'w').write(page)
os.replace(_tmp, 'engine/reports/top10_dip.html')
print('wrote engine/reports/top10_dip.html;', len(rt), 'trades; now', now)
print(T[['tk','side','signal','px','off']].round(1).to_string())

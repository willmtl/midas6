"""Every open lead on the live wheel (earnings skip), alone and stacked, vs the leverage frontier, plus a gap stress.
  A   held-no-option-day bull put 0.10/0.02 x2, whole contracts, max loss 15% of equity (wheel_spread_contracts.py)
  S   covered strangle on every share day: 0.20 put x1 with a 0.05 protective put (S5) or naked (S0); replaces A
  D   double calendar 0.15 delta 1%/wk at mid, missing long leg at intrinsic (wheel_dcal_fix.py)
  L   late-week take: QQQ > 200d SMA at prior close, 1-3 sessions left, put in profit, QQQ +0.5% intraday: buy back, sell
      a new 7d 0.20 put; per-share P&L from wheel_intraday_late_rows.csv x the live put's shares (e / strike)
  H   monthly 30d put 3% OTM x0.5 of equity notional, held to expiry (wheel_leads_combo.overlay_b, no take)
Gap stress: on every session, intrinsic loss of all open short/long puts + shares on an instant -10% / -20% QQQ gap, % of
equity; worst day reported. shortcut: intrinsic ignores time value (understates short-put losses a little) and the calendar
counts as its full debit; good enough to rank, not for a margin model."""
import numpy as np
import pandas as pd
L = open('engine/experiments/wheel_leads_combo.py').read().splitlines()
HB = {'HLOG': []}                                    # crash put only: skip its leverage frontier and FRED reads; HLOG = its buys for the page
exec('\n'.join(L[:23] + L[93:125]).replace('pnl[d] -= c.ask * 100 * n', 'pnl[d] -= c.ask * 100 * n; HLOG.append((d, c.strike, c.ask, c.expiration, n))'), HB)
overlay_b = HB['overlay_b']
s = open('engine/experiments/wheel_dcal_fix.py').read()
exec(s.split('miss = sorted')[0])                    # e, log, held, W, pA (fractional x2), dc (fixed), fs, edge, IS, OOS

legsA = (('P', 0.10, -1), ('P', 0.02, 1))
wid = {d: (sk - lk) / W.S[d] for d, _, sk, lk, _ in W.LOG}
kA = lambda d: np.floor(min(2, 0.15 / wid.get(d, np.inf)) * e[d] / W.S[d] / 100) * 100 * W.S[d] / e[d]
pA = W.path(W.HN, k=kA, legs=legsA, fee=0.65, slip=0.25)[0] - e; logA = list(W.LOG)
pS = {}
for n, lg in (('S5', (('P', 0.20, -1), ('P', 0.05, 1))), ('S0', (('P', 0.20, -1),))):
    pS[n] = W.path(held, k=1, legs=lg, fee=0.65, slip=0.25)[0] - e; pS[n + 'log'] = list(W.LOG)
pD = overlay(e, dc, dcal_ret(dc, 0.0), 0.01) - e
pH = overlay_b(e, otm=0.03, k=1e9); assert HB['HLOG']

q = bt.t['QQQ'].ind.adj.reindex(sess).ffill()
bull = (q > q.rolling(200).mean()).shift(1).fillna(False)
lr = pd.read_csv('engine/live/state/wheel_intraday_late_rows.csv', parse_dates=['d', 'f', 'x'])
lr = lr[(lr.kind == 'up 0.50%') & bull.reindex(lr.d).values].sort_values('d').groupby('f').head(1)
sh = lr.f.map(lambda f: e[f]) / lr.k                     # live put shares, cash-secured at 1x
# shortcut: P&L booked at the old put's expiry (the new put expires ~1 week later); fine for annual stats, not for daily DD detail
pL = pd.Series((lr.tot * sh).values, lr.x.values).groupby(level=0).sum().reindex(sess, fill_value=0).cumsum()
print(f"late takes {len(lr)}, mean ${lr.tot.mean():+.3f}/sh, total ${(lr.tot * sh).sum() / 1e3:+.0f}k", flush=True)

rows = {'live wheel': 0, 'A': pA, 'S5': pS['S5'], 'S0': pS['S0'], 'D': pD, 'L': pL, 'H': pH,
        'A+D': pA + pD, 'A+D+L': pA + pD + pL, 'A+D+L+H': pA + pD + pL + pH, 'A+D+H': pA + pD + pH, 'A+H': pA + pH,
        'S5+D': pS['S5'] + pD, 'S5+D+L': pS['S5'] + pD + pL, 'S5+D+L+H': pS['S5'] + pD + pL + pH,
        'S0+D+L': pS['S0'] + pD + pL, 'S0+D+L+H': pS['S0'] + pD + pL + pH,
        'D+H': pD + pH, 'S5+H': pS['S5'] + pH, 'S5+D+H': pS['S5'] + pD + pH}
print("cagr/sharpe/dd [all | IS <=2023 | OOS 2024+] | edge vs leverage at same DD (all, IS, OOS)")
for name, p in rows.items():
    g = e + p
    print(f"  {name:10s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | edge {edge(g, 'all'):+6.2f} {edge(g[IS], 'is'):+6.2f} {edge(g[OOS], 'oos'):+6.2f}", flush=True)

# gap stress
S = W.S
def yret(v, y):   # calendar-year return from the prior year-end close (first session included)
    p = v[:str(y - 1)]
    return v[:str(y)].iloc[-1] / (p.iloc[-1] if len(p) else v[str(y)].iloc[0]) - 1


def short_puts(entries):                                 # (start, end, strike, shares, sign)
    return entries
wl = []
for l in log:
    if l[1] == 'sold P':
        f, k, x = pd.Timestamp(l[0]), l[2], pd.Timestamp(l[4])
        end = min([x] + [pd.Timestamp(m[0]) for m in log if m[1] in ('rolled', 'took', 'stopped P', 'assigned') and pd.Timestamp(m[0]) >= f]
                  + list(lr.d[lr.f == f]))                 # put closed by roll / take / stop / assignment / late take
        wl.append((f, end, k, e[f] / k, -1))
spr = lambda L: [z for d, p_, sk, lk, n in L for z in ((d, p_, sk, n, -1), (d, p_, lk, n, 1)) if lk is not None] + \
                [(d, p_, sk, n, -1) for d, p_, sk, lk, n in L if lk is None]
ll = [(r.d, r.x + pd.Timedelta(days=7), r.nk, e[r.f] / r.k, -1) for r in lr.itertuples()]
books = {'wheel': wl, 'A': spr(logA), 'S5': spr(pS['S5log']), 'S0': spr(pS['S0log']), 'L': ll}
def gap(names, x, cal=False):
    worst = (0, None)
    for d in sess:
        S1 = S[d] * (1 - x)
        loss = x * S[d] * e[d] / S[d] if held[d] else 0.0          # shares fully invested
        for nm in names:
            for a, b, k, n, sg in books[nm]:
                if a <= d < b:
                    loss -= sg * n * max(k - S1, 0)
        loss += 0.01 * e[d] if cal else 0
        if loss / e[d] > worst[0]:
            worst = (loss / e[d], d)
    return worst
print("\nworst instant gap loss, % of equity (intrinsic; day):")
for nm, names, cal in (('live wheel', ['wheel'], False), ('A+D', ['wheel', 'A'], True), ('A+D+L', ['wheel', 'A', 'L'], True),
                       ('S5+D+L', ['wheel', 'S5', 'L'], True), ('S0', ['wheel', 'S0'], False),
                       ('S5+D', ['wheel', 'S5'], True), ('S0+D+L', ['wheel', 'S0', 'L'], True)):
    g10, g20 = gap(names, 0.10, cal), gap(names, 0.20, cal)
    print(f"  {nm:10s} -10%: {g10[0]:6.1%} ({g10[1]:%Y-%m-%d})  -20%: {g20[0]:6.1%} ({g20[1]:%Y-%m-%d})", flush=True)

import json, os
if os.environ.get('PAGE'):   # chart JSONs for the QQQ wheel page's three "best combo" tabs (chart_html.py, then tabs in qqq_wheel.html)
    from engine.experiments.wheel import stats
    from engine import indicators as ind
    QC = '\n'.join(open('engine/reports/qqq_chart.py').read().splitlines()[27:62])   # its wheel trade rows: sold/expired/assigned/called away/rolled
    print('wheel log kinds', sorted({m[1] for m in log}))
    RULE = {'A': "<b>A</b> on days the wheel holds shares with no option open, a 7d bull put spread 0.10/0.02 delta, whole contracts, up to 2 per 100 shares, max loss 15% of equity",
            'S5': "<b>S5</b> every 7d cycle the wheel holds shares, sell a 0.20-delta 7d put and buy a 0.05-delta put, 1 spread per 100 shares (bull put spread in share weeks)",
            'S0': "<b>S0</b> every 7d cycle the wheel holds shares, sell a naked 0.20-delta 7d put, 1 per 100 shares (covered strangle, no insurance)",
            'D': "<b>D</b> weekly double calendar 0.15 delta, 1% of equity debit, mid fills",
            'L': "<b>L</b> Wed-Fri, if QQQ is up 0.5% intraday and was above its 200-day SMA at the prior close, buy back the wheel put and sell a new 0.20-delta 7d put (first time per put)",
            'H': "<b>H</b> first session of each month, buy a ~30d QQQ put 3% OTM, x0.5 of equity notional, held to expiry"}
    full = {k: e + v for k, v in rows.items()}
    SAFE = bool(os.environ.get('SAFE'))   # SAFE=1: skip S0 (naked put on held shares) and L (two short puts): margin call / -77% on a gap
    S_ = {k: stats(v) for k, v in full.items() if not (SAFE and {'S0', 'L'} & set(k.split('+')))}
    pick = {'sharpe': max(S_, key=lambda k: (round(S_[k]['sharpe'], 2), S_[k]['max_dd'])), 'cagr': max(S_, key=lambda k: S_[k]['cagr'])}   # Sharpe tie at 2 decimals: shallower DD
    pick['middle'] = max((k for k in S_ if S_[k]['max_dd'] >= S_['live wheel']['max_dd'] and k not in pick.values()), key=lambda k: S_[k]['cagr'])
    if not SAFE:
        pick['spread_crash'] = 'A+H'   # user pick: live wheel + held-shares bull put spread + crash put
    why = {'spread_crash': 'the user picked it: live wheel + held-shares bull put spread + crash put', 'sharpe': 'highest Sharpe of all stacks', 'cagr': 'highest CAGR of all stacks',
           'middle': "highest CAGR among stacks whose max DD is no worse than the live wheel's (other two picks excluded)"}
    f2 = lambda v: f"{stats(v)['cagr'] * 100:.2f} / {stats(v)['sharpe']:.2f} / {stats(v)['max_dd'] * 100:.2f}"
    st = lambda v: {**stats(v), 'cagr 2020-23': stats(v[IS])['cagr'], 'cagr 2024+': stats(v[OOS])['cagr']}
    gaps = {'A+D+L+H': ['wheel', 'A', 'L'], 'A+D+L': ['wheel', 'A', 'L'], 'A+D+H': ['wheel', 'A'], 'A+H': ['wheel', 'A'], 'A+D': ['wheel', 'A'], 'A': ['wheel', 'A'],
            'S5+D+L': ['wheel', 'S5', 'L'], 'S5+D+L+H': ['wheel', 'S5', 'L'], 'S0+D+L': ['wheel', 'S0', 'L'], 'S0+D+L+H': ['wheel', 'S0', 'L']}
    for tag, nm in pick.items():
        parts = nm.split('+')
        b = full[nm]
        eq = {f'best {tag} ({nm})': b, 'live wheel': full['live wheel']}
        eq.update({f'wheel + {z} only': full[z] for z in parts if len(parts) > 1})   # each part alone on the live wheel
        ns = dict(log=log, e=b, sess=list(sess), S=bt.t['QQQ'].close, x=bt.t['QQQ'].ind, b=bt.t['QQQ'].bars, e50=ind.ema(bt.t['QQQ'].ind.adj, 50),
                  d=lambda v: str(v)[:10], PD=0.20, DTE=7, CD=0.50)
        exec(QC, ns)
        tr = [r[:6] + ['Wheel: ' + r[6]] for r in ns['rows']]
        if 'D' in parts:
            tr += [[str(d.date()), 'calendar', float(x.PK), float(sum(x[s + 'mid'][0] for s in 'PC')), str(x.x.date()), float(b[d]),
                    f"D: sold 7d put {x.PK:g} + call {x.CK:g}, bought the same strikes ~30d, debit {sum(x[s + 'mid'][0] for s in 'PC'):.2f}/sh at mid, 1% of equity; closed {x.x.date()} {rr * 100:+.1f}% of debit"]
                   for (d, x), rr in zip(dc.iterrows(), dcal_ret(dc, 0.0).values)]
        if 'H' in parts:
            tr += [[str(d.date()), 'bought P', float(k), float(a), str(x.date()), float(b[d]),
                    f"H: bought {n} ~30d puts {k:g} (3% OTM) at the {a:.2f} ask, x0.5 of equity notional; held to expiry, or sold at the bid on the next month's first session if that comes first"]
                   for d, k, a, x, n in HB['HLOG']]
        if 'A' in parts:
            tr += [[str(d.date()), 'sold P', float(sk), None, str(x.date()), float(b[d]), f"A: bull put spread {sk:g}/{lk:g}, {n:.0f} shares"] for d, x, sk, lk, n in logA]
        for z in ('S5', 'S0'):
            if z in parts:
                tr += [[str(d.date()), 'sold P', float(sk), None, str(x.date()), float(b[d]), f"{z}: share-week put {sk:g}" + (f"/{lk:g}" if lk is not None else '') + f", {n:.0f} shares"]
                       for d, x, sk, lk, n in pS[z + 'log']]
        if 'L' in parts:
            tr += [[str(r.d.date()), 'sold P', float(r.nk), None, str((r.x + pd.Timedelta(days=7)).date()), float(b[r.d]),
                    f"L: late take ${r.tk:+.2f}/sh on the {r.k:g} put, re-sold {r.nk:g}, total ${r.tot:+.2f}/sh"] for r in lr.itertuples()]
        gl = gaps.get(nm, ['wheel'] + [z for z in parts if z in books])
        g10, g20 = (gap(gl, x, 'D' in parts) for x in (0.10, 0.20))
        w10, w20 = gap(['wheel'], 0.10), gap(['wheel'], 0.20)
        yr = ''.join(f"<tr><td>{y}</td>" + ''.join(f"<td>{yret(v, y) * 100:+.1f}%</td>" for v in eq.values()) + "</tr>"
                     for y in sorted(set(sess.year)))
        desc = f"""<p><b>Pick.</b> {nm}: {why[tag]}{' among stacks with no liquidation risk (S0 and L excluded)' if SAFE else ''} (Sharpe first / CAGR first / middle ground tabs use the same stack list). No wheel rule changes.</p>
<p><b>Rules.</b> Live wheel (7d 0.20-delta puts, +roll, earnings skip, 0.50-delta calls on down+intra days), plus: {'; '.join(RULE[c] for c in parts)}.</p>
<p><b>Result (CAGR / Sharpe / max DD, 2020-03 to now).</b> Live wheel {f2(full['live wheel'])}. {nm} {f2(b)}.
Edge vs the plain wheel at the leverage giving the same DD: {edge(b, 'all'):+.2f} (IS {edge(b[IS], 'is'):+.2f}, OOS {edge(b[OOS], 'oos'):+.2f}).</p>
<p><b>All stacks (CAGR / Sharpe / DD).</b> {'; '.join(f"{k} {f2(v)}" for k, v in full.items())}.</p>
<p><b>Gap risk.</b> Worst instant loss on intrinsic, crash put ignored: live wheel -10% gap {w10[0] * 100:.1f}% / -20% gap {w20[0] * 100:.1f}% of equity;
{nm} {g10[0] * 100:.1f}% / {g20[0] * 100:.1f}%.{" L as modelled keeps its re-sold put a week past the old expiry while the wheel sells its next put (two short puts at once); live, the re-sold put should replace the next wheel put (untested)." if 'L' in parts else ''}</p>
<p><b>Not modelled.</b> L P&amp;L booked at the old put's expiry; overlays not compounded on themselves; margin; assignment of spread legs (cash at expiry).</p>
<p><b>By year.</b></p><table><tr><th>year</th>{''.join(f'<th>{k}</th>' for k in eq)}</tr>{yr}</table>
<p>Source: <code>engine/experiments/wheel_combo_full.py</code> (PAGE=1), RESEARCH_LOG 2026-12-16 full combo. Status: candidate, not in live.</p>"""
        tr.sort(key=lambda r: r[0])
        _dst = f'engine/reports/qqq_wheel_combo_{tag}{"_safe" if SAFE else ""}_chart.json'
        _tmp = str(_dst) + ".tmp"
        json.dump(dict(desc=desc, title=f'QQQ wheel best combo{" (no liquidation risk)" if SAFE else ""}, {tag}: {nm}, 2020-03 to now', note=f"{len(tr)} trades: wheel + every overlay entry. Marker = strike.",
                       stats={k: st(v) for k, v in eq.items()}, dates=[str(d.date()) for d in sess],
                       equity={k: list(v.reindex(sess).values) for k, v in eq.items()},
                       names={'QQQ': dict(px=list(W.S.reindex(sess).values), trades=tr, shade=[0] * len(sess), panels=[])}),
                  open(_tmp, 'w'), default=float)
        os.replace(_tmp, _dst)
        print(f"page {tag}: {nm}", flush=True)

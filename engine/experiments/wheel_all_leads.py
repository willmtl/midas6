"""All open leads stacked on the live wheel (earnings skip), dollar P&L added on the wheel's equity:
  A    held-shares bull put 0.10/0.02 x2 on held days with no option open (no earnings skip), wheel_gated_put_check.path
  D    double calendar 0.15 delta, 1% of equity per week, fill at mid (0) or 25% of the way to natural (wheel_ideas_batch6)
  CS   CPI short ATM straddle x1 equity notional; CF  CPI 3% iron fly x2 (cpi_iron_fly.trades, missing legs priced)
  rich = CPI implied move above the median of prior CPI events (proxy: batch3's rich used the 7d/21d IV ratio)."""
import pandas as pd
import engine.experiments.wheel_gated_put_check as W
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_overlay_mtm import bt, sess, edge, fs, IS, OOS
from engine.experiments.wheel_ideas_batch6 import dcal_weeks, dcal_ret, overlay
from engine.experiments.cpi_iron_fly import trades

e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
               puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]
e = e.reindex(sess).ffill()
held, opt = pd.Series(False, sess), pd.Series(False, sess)
for l in log:
    if l[1] == 'assigned':
        held[l[0]:] = True
    elif l[1] == 'called away':
        held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
    elif l[1] in ('sold P', 'sold C'):
        opt[l[0]:pd.Timestamp(l[4])] = True
W.E0, W.held, W.HN = e, held, held & ~opt
pA = W.path(W.HN, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)[0] - e

dc = dcal_weeks(bt, 0.15)
pD = {phi: overlay(e, dc, dcal_ret(dc, phi), 0.01) - e for phi in (0.0, 0.25)}

cpi = trades(bt)
cpi = cpi[cpi.index >= sess[0]]
rich = cpi.im > cpi.im.expanding().median().shift(1)
prev = e.shift(1)
cp = lambda r: (prev.reindex(r.index) * r).reindex(sess, fill_value=0).fillna(0).cumsum()
pCS, pCF = {k: cp(cpi.short[m]) for k, m in (('rich', rich), ('all', cpi.short.notna()))}, \
           {k: cp(2 * cpi['f3%'][m].dropna()) for k, m in (('rich', rich), ('all', cpi.short.notna()))}
print(f"CPI events {len(cpi)}, rich {rich.sum()}; dcal weeks {len(dc)}", flush=True)

rows = {'live wheel': 0, '+A spread': pA, '+D dcal mid': pD[0.0], '+D dcal 25% fill': pD[0.25],
        '+CS straddle rich': pCS['rich'], '+CS straddle all': pCS['all'], '+CF fly 3% x2 rich': pCF['rich'], '+CF fly 3% x2 all': pCF['all'],
        'A+D mid': pA + pD[0.0], 'A+D 25%': pA + pD[0.25],
        'A+D mid+CS+CF rich': pA + pD[0.0] + pCS['rich'] + pCF['rich'], 'A+D 25%+CS+CF rich': pA + pD[0.25] + pCS['rich'] + pCF['rich']}
print("cagr/sharpe/dd [all | IS <=2023 | OOS 2024+] | edge vs leverage at same DD (all, IS, OOS)")
for name, p in rows.items():
    g = e + p
    print(f"  {name:22s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | edge {edge(g, 'all'):+6.2f} {edge(g[IS], 'is'):+6.2f} {edge(g[OOS], 'oos'):+6.2f}", flush=True)

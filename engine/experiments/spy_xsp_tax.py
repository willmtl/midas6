# List 11 #7: SPY vs XSP after-tax break-even (RESEARCH_LOG 2026-12-21 TODO item 7). Same signal in both: every Friday
# sell one put ~3% OTM (strike nearest spot x 0.97) on the first Friday expiry 5-10 days out, at the bid of the closing
# NBBO (16:15, both chains cached; read straight from the parquet cache so no refetch), held to expiry. SPY: physical,
# American (assignment taken as intrinsic at the expiry close; early exercise ignored); XSP: European, cash, PM-settled
# on SPX/10 (FRED SP500). Whole contracts, 1:1 (notional ~equal). Costs: $0.65/contract both (XSP adds ~$0.0x Cboe
# fees, ignored). P&L per trade as % of strike notional. Tax: SPY short-term rate t_st; XSP Section 1256 60% x t_lt +
# 40% x t_st, both with yearly netting (losses offset other gains at the same rates). Break-even: the 1256 rate saving
# that offsets XSP's pre-tax shortfall (or adds to its lead).
# Output: engine/reports/spy_xsp_tax.txt; `... spy_xsp_tax 1550` -> spy_xsp_tax_1550.txt (15:50 quotes, 2021+)
import glob, numpy as np, pandas as pd
import engine.data as D
import sys
Q1550 = sys.argv[1:] == ['1550']   # 15:50 NBBO: SPY chain_1550 cache, XSP one chain_5m fetch per Friday (ThetaData, serial)
def chain(tk):
    fs = {}
    if Q1550 and tk == 'XSP': return None
    for f in sorted(glob.glob(f'engine/.cache/{"chain_1550" if Q1550 else "chain_eod"}/{tk}/*.parquet')): fs[f.split('/')[-1][:4]] = f   # latest copy per year
    c = pd.concat([pd.read_parquet(f) for f in fs.values()], ignore_index=True)
    c['date'], c['expiration'] = pd.to_datetime(c.date), pd.to_datetime(c.expiration)
    return c[(c.right == 'P') & (c.bid > 0) & (c.ask >= c.bid)]
spot = {'SPY': D.bars('SPY').close, 'XSP': D.fred('SP500').dropna() / 10}
spot['SPY'].index = pd.to_datetime(spot['SPY'].index).tz_localize(None).normalize()
spot['XSP'].index = pd.to_datetime(spot['XSP'].index)
C = {tk: chain(tk) for tk in ('SPY', 'XSP')}
fri = sorted(set(C['SPY'].date[C['SPY'].date.dt.weekday == 4]) & set(spot['XSP'].index) & (set(C['XSP'].date) if not Q1550 else set(C['SPY'].date)))
if Q1550:
    NY, X = 'America/New_York', []
    for d in fri:
        if d < pd.Timestamp('2021-01-01'): continue   # XSP 5m chains start 2021 in ThetaData
        try: q = D.chain_5m('XSP', str(d.date()), str((d + pd.Timedelta(days=7)).date()))
        except Exception as err: print('skip', d.date(), err, flush=True); continue
        if q is None or not len(q): continue
        q = q[(q.right == 'P') & (q.timestamp == d.tz_localize(NY) + pd.Timedelta('15h50min'))]
        X.append(q.assign(date=d, expiration=d + pd.Timedelta(days=7))[['date', 'expiration', 'right', 'strike', 'bid', 'ask']])
    C['XSP'] = pd.concat(X, ignore_index=True); C['XSP'] = C['XSP'][(C['XSP'].bid > 0) & (C['XSP'].ask >= C['XSP'].bid)]
    fri = sorted(set(fri) & set(C['XSP'].date))
rows = []
for d in fri:
    ex = pd.Timestamp(d) + pd.Timedelta(days=7)
    for tk in ('SPY', 'XSP'):
        g = C[tk][(C[tk].date == d) & (C[tk].expiration == ex)]
        s = spot[tk].get(d, np.nan)
        if not len(g) or not np.isfinite(s) or ex not in spot[tk].index: continue
        r = g.iloc[(g.strike - s * .97).abs().argmin()]
        st = spot[tk][ex]
        rows.append(dict(d=d, tk=tk, K=r.strike, bid=r.bid, ask=r.ask, half=(r.ask - r.bid) / 2,
                         pnl=(r.bid - max(r.strike - st, 0) - 0.0065) / r.strike, pmid=((r.bid + r.ask) / 2 - max(r.strike - st, 0) - 0.0065) / r.strike, mid=((r.bid + r.ask) / 2) / r.strike,
                         mny=r.strike / s - 1))
R = pd.DataFrame(rows)
both = R.pivot_table(index='d', columns='tk', values='pnl').dropna()
R = R[R.d.isin(both.index)]
out = [f'Fridays with both chains and a 7-day expiry: {len(both)} ({both.index.min():%Y-%m-%d}..{both.index.max():%Y-%m-%d}); 1 put ~3% OTM each, bid at {"15:50" if Q1550 else "16:15"}, held to expiry']
for tk, g in R.groupby('tk'):
    out.append(f"  {tk}: half-spread median {(g.half / g.K * 1e4).median():.2f}bp of strike (p90 {(g.half / g.K * 1e4).quantile(.9):.2f}), "
               f"bid/mid median {(g.bid / ((g.bid + g.ask) / 2)).median():.3f}, moneyness median {g.mny.median():+.2%}")
dd = both.XSP - both.SPY; top = dd.abs().nlargest(max(1, len(dd) // 20)).index
yr = both.groupby(both.index.year).sum() * 100
out.append(f"\npre-tax P&L, % of strike notional, summed (1 contract/week)\n{yr.round(2).to_string()}\n  total SPY {both.SPY.sum() * 100:+.2f} XSP {both.XSP.sum() * 100:+.2f}; "
           f"IS 2020-23 diff {dd[:'2023'].sum() * 100:+.2f} OOS 2024+ {dd['2024':].sum() * 100:+.2f}; median weekly diff {dd.median() * 1e4:+.2f}bp, "
           f"top5% |diff| weeks carry {dd[top].sum() * 100:+.2f}, rest {dd.drop(top).sum() * 100:+.2f}; worst week SPY {both.SPY.min() * 100:+.2f} XSP {both.XSP.min() * 100:+.2f}")
# after tax, yearly netting; a losing year's loss is worth the same rate (offsets other gains)
out.append('\nafter-tax total (% of notional) by bracket: t_st / t_lt incl. 3.8% NIIT where it applies')
for t_st, t_lt in ((.22, .15), (.24, .15), (.32, .15), (.35, .20), (.37, .20), (.408, .238)):
    t56 = .6 * t_lt + .4 * t_st
    a_spy, a_xsp = (yr.SPY * (1 - t_st)).sum(), (yr.XSP * (1 - t56)).sum()
    # break-even rate gap: XSP_pre (1 - t56) = SPY_pre (1 - t_st) -> needed saving t_st - t56
    need = 1 - (1 - t_st) * yr.SPY.sum() / yr.XSP.sum() if yr.XSP.sum() > 0 else np.nan
    out.append(f"  {t_st:.1%}/{t_lt:.1%}: 1256 blended {t56:.1%} (saving {t_st - t56:.1%}); SPY {a_spy:+.2f} XSP {a_xsp:+.2f} -> XSP {a_xsp - a_spy:+.2f}; "
               f"XSP wins if its rate <= {need:.1%} (needs saving >= {t_st - need:+.1%}); IS diff {(yr.XSP[yr.index < 2024] * (1 - t56) - yr.SPY[yr.index < 2024] * (1 - t_st)).sum():+.2f} OOS {(yr.XSP[yr.index >= 2024] * (1 - t56) - yr.SPY[yr.index >= 2024] * (1 - t_st)).sum():+.2f}")
print('\n'.join(out)); open(f'engine/reports/spy_xsp_tax{"_1550" if Q1550 else ""}.txt', 'w').write('\n'.join(out) + '\n')
R.to_csv(f'engine/reports/spy_xsp_tax{"_1550" if Q1550 else ""}_rows.csv', index=False)
# OOS-only break-even (2024+, quotes tighter) and fills at mid (upper bound: what a patient limit order could get)
for nm, col, y0 in (('bid fills OOS 2024+', 'pnl', 2024), ('mid fills full', 'pmid', 2020), ('mid fills OOS 2024+', 'pmid', 2024)):
    y = R[R.d.dt.year >= y0].pivot_table(index='d', columns='tk', values=col).dropna().sum() * 100
    out2 = [f'\n{nm}: pre-tax SPY {y.SPY:+.2f} XSP {y.XSP:+.2f}']
    for t_st, t_lt in ((.24, .15), (.32, .15), (.37, .20), (.408, .238)):
        t56 = .6 * t_lt + .4 * t_st; need = 1 - (1 - t_st) * y.SPY / y.XSP if y.XSP > 0 else np.nan
        out2.append(f"  {t_st:.1%}/{t_lt:.1%}: XSP after-tax {y.XSP * (1 - t56):+.2f} vs SPY {y.SPY * (1 - t_st):+.2f}; break-even XSP rate {need:.1%} (1256 blended {t56:.1%})")
    print('\n'.join(out2)); open(f'engine/reports/spy_xsp_tax{"_1550" if Q1550 else ""}.txt', 'a').write('\n'.join(out2) + '\n')

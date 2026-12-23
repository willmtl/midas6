# List 11 #7: SPY vs XSP after-tax break-even (RESEARCH_LOG 2026-12-21 TODO item 7). Same signal in both: every Friday
# sell one put ~3% OTM (strike nearest spot x 0.97) on the first Friday expiry 5-10 days out, at the bid of the closing
# NBBO (16:15, both chains cached; read straight from the parquet cache so no refetch), held to expiry. SPY: physical,
# American (assignment taken as intrinsic at the expiry close; early exercise ignored); XSP: European, cash, PM-settled
# on SPX/10 (FRED SP500). Whole contracts, 1:1 (notional ~equal). Costs: $0.65/contract both (XSP adds ~$0.0x Cboe
# fees, ignored). P&L per trade as % of strike notional. Tax: SPY short-term rate t_st; XSP Section 1256 60% x t_lt +
# 40% x t_st, both with yearly netting (losses offset other gains at the same rates). Break-even: the 1256 rate saving
# that offsets XSP's pre-tax shortfall (or adds to its lead).
# Output: engine/reports/spy_xsp_tax.txt
import glob, numpy as np, pandas as pd
import engine.data as D
def chain(tk):
    fs = {}
    for f in sorted(glob.glob(f'engine/.cache/chain_eod/{tk}/*.parquet')): fs[f.split('/')[-1][:4]] = f   # latest copy per year
    c = pd.concat([pd.read_parquet(f) for f in fs.values()], ignore_index=True)
    c['date'], c['expiration'] = pd.to_datetime(c.date), pd.to_datetime(c.expiration)
    return c[(c.right == 'P') & (c.bid > 0) & (c.ask >= c.bid)]
spot = {'SPY': D.bars('SPY').close, 'XSP': D.fred('SP500').dropna() / 10}
spot['SPY'].index = pd.to_datetime(spot['SPY'].index).tz_localize(None).normalize()
spot['XSP'].index = pd.to_datetime(spot['XSP'].index)
C = {tk: chain(tk) for tk in ('SPY', 'XSP')}
fri = sorted(set(C['SPY'].date[C['SPY'].date.dt.weekday == 4]) & set(C['XSP'].date) & set(spot['XSP'].index))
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
                         pnl=(r.bid - max(r.strike - st, 0) - 0.0065) / r.strike, mid=((r.bid + r.ask) / 2) / r.strike,
                         mny=r.strike / s - 1))
R = pd.DataFrame(rows)
both = R.pivot_table(index='d', columns='tk', values='pnl').dropna()
R = R[R.d.isin(both.index)]
out = [f'Fridays with both chains and a 7-day expiry: {len(both)} ({both.index.min():%Y-%m-%d}..{both.index.max():%Y-%m-%d}); 1 put ~3% OTM each, bid at 16:15, held to expiry']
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
               f"XSP wins if its rate <= {need:.1%} (needs saving >= {t_st - need:+.1%}); IS diff {(yr.XSP[:4] * (1 - t56) - yr.SPY[:4] * (1 - t_st)).sum():+.2f} OOS {(yr.XSP[4:] * (1 - t56) - yr.SPY[4:] * (1 - t_st)).sum():+.2f}")
print('\n'.join(out)); open('engine/reports/spy_xsp_tax.txt', 'w').write('\n'.join(out) + '\n')
R.to_csv('engine/reports/spy_xsp_tax_rows.csv', index=False)

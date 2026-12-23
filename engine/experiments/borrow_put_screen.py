# List 11 #8: borrow-stripped put screen. Put IV richness partly reflects borrow (hard-to-borrow stock = low forward =
# rich puts). Strip it with the parity-implied forward: at the ATM strike F = K + (C - P) e^{rT} (European approx on
# American mids), implied borrow = r - q - ln(F/S)/T (q = trailing-12m cash dividends / S). Plain screen: 5% OTM put IV
# (spot S, T-bill r) - RV20; stripped: the same put's Black-76 IV on F - RV20. Each Friday, names with cached 15:50
# chains (AAPL AMZN AVGO COST GOOGL META MSFT NVDA TSLA), expiry nearest 30 days: sell that put at the bid, hold to
# expiry, settle on the raw close (holds spanning a split skipped). Cross-section per Friday: top 3 vs bottom 3 by each
# screen, P&L % of strike. No borrow-fee history (IBKR/Markit) is on disk: the "borrow" here is the parity-implied one.
# Output: engine/reports/borrow_put_screen.txt
import glob, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol
N = ['AAPL', 'AMZN', 'AVGO', 'COST', 'GOOGL', 'META', 'MSFT', 'NVDA', 'TSLA']
r3 = D.fred('DTB3').dropna() / 100; r3.index = pd.to_datetime(r3.index)
def chain(tk):
    fs = {}
    for f in sorted(glob.glob(f'engine/.cache/chain_1550/{tk}/*.parquet')): fs[f.split('/')[-1][:4]] = f
    c = pd.concat([pd.read_parquet(f) for f in fs.values()], ignore_index=True)
    c['date'], c['expiration'] = pd.to_datetime(c.date), pd.to_datetime(c.expiration)
    return c[(c.bid > 0) & (c.ask >= c.bid)]
rows = []
for tk in N:
    c = chain(tk); b = D.bars(tk); cl = b.close.copy(); cl.index = pd.to_datetime(cl.index).tz_localize(None).normalize()
    rv = np.log(cl).diff().rolling(20).std() * 252 ** .5
    dv = D.dividends(tk); dv = pd.Series(dv.cash_amount.astype(float).values, index=pd.to_datetime(dv.ex_dividend_date)).sort_index()
    sp = pd.to_datetime(D.splits(tk).execution_date)
    for d, g in c[c.date.dt.weekday == 4].groupby('date'):
        ex = g.expiration.unique(); x = min(ex, key=lambda e: abs((e - d).days - 30))
        if abs((x - d).days - 30) > 10 or x not in cl.index or ((sp > d) & (sp <= x)).any(): continue
        try: bb = D.bars_5m(tk, str(d.date())); S = float(bb.open.iloc[-2])
        except Exception: continue
        g = g[g.expiration == x]; T = (x - d).days / 365; r = float(r3.asof(d))
        P, C_ = g[g.right == 'P'].set_index('strike'), g[g.right == 'C'].set_index('strike')
        ks = P.index.intersection(C_.index)
        if not len(ks): continue
        k0 = ks[np.abs(ks - S).argmin()]
        F = k0 + ((C_.bid[k0] + C_.ask[k0]) / 2 - (P.bid[k0] + P.ask[k0]) / 2) * np.exp(r * T)
        q = dv[(dv.index > d - pd.Timedelta(days=365)) & (dv.index <= d)].sum() / S
        kp = P.index[np.abs(P.index - S * .95).argmin()]; m = (P.bid[kp] + P.ask[kp]) / 2
        iv_p = float(implied_vol(m, S, kp, T, 'P', r)); iv_f = float(implied_vol(m * np.exp(r * T), F, kp, T, 'P', 0.0))
        rows.append(dict(tk=tk, d=d, S=S, F=F, borrow=r - q - np.log(F / S) / T, iv_p=iv_p, iv_f=iv_f, rv=rv.get(d, np.nan),
                         pnl=(P.bid[kp] - max(kp - cl[x], 0)) / kp))
R = pd.DataFrame(rows).dropna(); R['plain'] = R.iv_p - R.rv; R['strip'] = R.iv_f - R.rv; R['oos'] = R.d >= '2024'
out = [f"rows {len(R)} ({R.tk.nunique()} names, {R.d.nunique()} Fridays); implied borrow (ann.) median by name: "
       + ', '.join(f"{t} {v * 100:+.2f}%" for t, v in R.groupby('tk').borrow.median().items()),
       f"  |iv_f - iv_p| median {(R.iv_f - R.iv_p).abs().median() * 100:.2f} vol pts, p90 {(R.iv_f - R.iv_p).abs().quantile(.9) * 100:.2f}; "
       f"rank corr plain vs strip {R.plain.rank().corr(R.strip.rank()):.3f}"]
for sc in ('plain', 'strip'):
    top, bot = [], []
    for d, g in R.groupby('d'):
        if len(g) < 6: continue
        g = g.sort_values(sc); top.append((d, g.pnl.iloc[-3:].mean())); bot.append((d, g.pnl.iloc[:3].mean()))
    tp, bt = pd.Series(dict(top)), pd.Series(dict(bot)); df = (tp - bt) * 100; tt = df.abs().nlargest(max(1, len(df) // 20)).index
    out.append(f"\n{sc}: top3 - bottom3 per Friday (pt of strike) sum {df.sum():+.2f} IS {df[:'2023'].sum():+.2f} OOS {df['2024':].sum():+.2f} | "
               f"median {df.median():+.3f} win {(df > 0).mean():.0%} | top5% |x| weeks {df[tt].sum():+.2f}, rest {df.drop(tt).sum():+.2f}; "
               f"top3 alone sum {tp.sum() * 100:+.2f} worst week {tp.min() * 100:+.2f}, bottom3 sum {bt.sum() * 100:+.2f} worst {bt.min() * 100:+.2f}")
    for o, g in R.groupby('oos'): out.append(f"  {'OOS' if o else 'IS '} rank corr({sc}, pnl) {g[sc].rank().corr(g.pnl.rank()):+.3f} n {len(g)}")
print('\n'.join(out)); open('engine/reports/borrow_put_screen.txt', 'w').write('\n'.join(out) + '\n')
R.to_csv('engine/reports/borrow_put_screen_rows.csv', index=False)

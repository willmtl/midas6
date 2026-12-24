"""Hard-to-borrow part of the borrow-stripped put screen (follow-up to borrow_put_screen.py), now with real IBKR borrow fees
(engine.data.borrow(), IBorrowDesk). Universe: every name with cached full EOD chains (engine/.cache/chain_eod, 16:15 quotes;
no 15:50 chains exist for these names, spot = the 16:00 close). Fridays, expiration nearest 30 days (+-10).
  (1) Does the market price the fee? Implied borrow from ATM put-call parity, b = r - q - ln(F/S)/T, vs IBKR fee on that day.
  (2) Screens on the 5% OTM put: plain = IV(spot, T-bill) - RV20; parity = Black-76 IV on the parity forward - RV20;
      ibkr = Black-76 IV on F = S e^{(r - q - fee) T} - RV20. Each Friday, top fifth by screen: sell the put at the bid;
      bottom fifth: buy at the ask; held to expiration, settled on the raw close; P&L % of strike. Holds spanning a split skipped.
IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -W ignore -m engine.experiments.borrow_put_screen_htb"""
import glob, os, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol

N = sorted(os.listdir('engine/.cache/chain_eod'))
r3 = D.fred('DTB3').dropna() / 100; r3.index = pd.to_datetime(r3.index)
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'], filters=[('ticker', 'in', N)])
B = {t: g.groupby('date').fee.max().sort_index() for t, g in B.groupby('ticker', observed=True)}   # several conids: max

rows = []
for tk in N:
    try:
        c = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'engine/.cache/chain_eod/{tk}/*.parquet'))], ignore_index=True)
        b = D.bars(tk); dv = D.dividends(tk); sp = pd.to_datetime(D.splits(tk).execution_date)
    except Exception as e:
        print('skip', tk, type(e).__name__, flush=True); continue
    c['date'], c['expiration'] = pd.to_datetime(c.date), pd.to_datetime(c.expiration)
    c = c[(c.bid > 0) & (c.ask >= c.bid) & (c.date.dt.weekday == 4)]
    cl = b.close.copy(); cl.index = pd.to_datetime(cl.index).tz_localize(None).normalize()
    rv = np.log(b.adj_close.set_axis(cl.index)).diff().rolling(20).std() * 252 ** .5
    dv = pd.Series(dv.cash_amount.astype(float).values, index=pd.to_datetime(dv.ex_dividend_date)).sort_index()
    fee = B.get(tk, pd.Series(dtype=float, index=pd.DatetimeIndex([])))
    for d, g in c.groupby('date'):
        if d not in cl.index: continue
        ex = g.expiration.unique(); x = min(ex, key=lambda e: abs((e - d).days - 30))
        if abs((x - d).days - 30) > 10 or x > cl.index[-1] or ((sp > d) & (sp <= x)).any(): continue
        S, T, r = cl[d], (x - d).days / 365, float(r3.asof(d))
        g = g[g.expiration == x].drop_duplicates(['strike', 'right'], keep='last'); P, C_ = g[g.right == 'P'].set_index('strike'), g[g.right == 'C'].set_index('strike')
        ks = P.index.intersection(C_.index)
        if not len(ks): continue
        k0 = ks[np.abs(ks - S).argmin()]
        F = k0 + ((C_.bid[k0] + C_.ask[k0]) / 2 - (P.bid[k0] + P.ask[k0]) / 2) * np.exp(r * T)
        if not F > 0: continue
        q = dv[(dv.index > d - pd.Timedelta(days=365)) & (dv.index <= d)].sum() / S
        f = fee[(fee.index <= d) & (fee.index >= d - pd.Timedelta(days=7))]
        f = f.iloc[-1] / 100 if len(f) else np.nan
        kp = P.index[np.abs(P.index - S * .95).argmin()]; m = (P.bid[kp] + P.ask[kp]) / 2
        F_ib = S * np.exp((r - q - f) * T)
        iv = [float(implied_vol(m, S, kp, T, 'P', r))] + [float(implied_vol(m * np.exp(r * T), FF, kp, T, 'P', 0.0)) for FF in (F, F_ib)]
        pay = max(kp - cl.asof(x), 0)
        rows.append(dict(tk=tk, d=d, S=S, T=T, fee=f, implied=r - q - np.log(F / S) / T, iv_p=iv[0], iv_par=iv[1], iv_ib=iv[2],
                         rv=rv.get(d, np.nan), spr=(P.ask[kp] - P.bid[kp]) / m, sell=(P.bid[kp] - pay) / kp, buy=(pay - P.ask[kp]) / kp))
    print(tk, len(rows), flush=True)

R = pd.DataFrame(rows); R['oos'] = R.d >= '2024'
R.to_csv('engine/reports/borrow_put_screen_htb_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f'n {len(r)}'
    q, top = r.quantile([.05, .5]), max(1, len(r) // 20)
    return (f'n {len(r):5d} med {q[.5] * 100:+6.2f} win {(r > 0).mean():4.0%} ex-top5% mean {r.sort_values().iloc[:-top].mean() * 100:+6.2f} '
            f'p5 {q[.05] * 100:+7.2f} worst {r.min() * 100:+6.1f}')
M = R.dropna(subset=['fee', 'implied'])
bk = pd.cut(M.fee, [-1, .01, .05, .2, .5, 99], labels=['<=1%', '1-5%', '5-20%', '20-50%', '>50%'])
out = [f'rows {len(R)} ({R.tk.nunique()} names, {R.d.nunique()} Fridays); with IBKR fee {len(M)}',
       '(1) implied borrow (parity) vs IBKR fee, by fee bucket: median fee | median implied | median implied-fee | spearman | n']
for k, g in M.groupby(bk, observed=True):
    out.append(f'  {k:>7s} {g.fee.median() * 100:6.1f}% {g.implied.median() * 100:7.1f}% {(g.implied - g.fee).median() * 100:+7.1f} '
               f'{g.fee.rank().corr(g.implied.rank()):+.2f} {len(g):6d}  names {g.tk.nunique()}')
H = M[M.fee >= .05]
out.append(f'  fee >= 5%: spearman {H.fee.rank().corr(H.implied.rank()):+.2f}; within-name spearman median '
           f'{H.groupby("tk").apply(lambda g: g.fee.rank().corr(g.implied.rank()) if len(g) >= 10 else np.nan).median():+.2f}; '
           f'|iv_ib - iv_p| median {(H.iv_ib - H.iv_p).abs().median() * 100:.1f} vol pt, |iv_par - iv_p| {(H.iv_par - H.iv_p).abs().median() * 100:.1f}')

def legs(X, col):
    X = X.dropna(subset=[col, 'sell', 'buy']); X = X[X.groupby('d')[col].transform('size') >= 5]
    pct = X.groupby('d')[col].rank(pct=True)
    return X[pct > .8], X[pct <= .2]
for name, U in (('all names', R), ('fee >= 5% names only', R[R.fee >= .05]), ('fee < 1% names only', R[R.fee < .01])):
    out.append(f'\n(2) {name}: sell top fifth (rich) at bid, buy bottom fifth (cheap) at ask; P&L % strike per put')
    for s in ('iv_p', 'iv_par', 'iv_ib'):
        U = U.assign(**{f'{s}_x': U[s] - U.rv}); top, bot = legs(U, f'{s}_x')
        for lab, x in (('sell top', top.sell), ('buy bottom', bot.buy)):
            out += [f'  {s:6s} {lab:10s} IS  {st(x[~top.oos if lab == "sell top" else ~bot.oos])}',
                    f'  {"":6s} {"":10s} OOS {st(x[top.oos if lab == "sell top" else bot.oos])}']
out.append('\n(3) hard to borrow (fee >= 5%): sell the put only when the screen > 0 (IV above RV20) vs every row')
for s in ('all', 'iv_p', 'iv_par', 'iv_ib'):
    x = H if s == 'all' else H[(H[s] - H.rv) > 0]
    out += [f'  {s:6s} IS  {st(x.sell[~x.oos])}', f'  {"":6s} OOS {st(x.sell[x.oos])}']
print('\n'.join(out)); open('engine/reports/borrow_put_screen_htb.txt', 'w').write('\n'.join(out) + '\n')

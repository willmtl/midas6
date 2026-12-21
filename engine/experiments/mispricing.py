"""Six "mispriced option" tests on ThetaData EOD closing bid/ask, 2020-01 to 2026-12. Sell at the bid, buy at the ask
(mid shown too); P&L in % of spot at entry; stock hedges cost nothing (shortcut: ignores stock spread, small on ETFs).
 vrp   - monthly short ATM straddle (unhedged and daily delta-hedged) and short 25-delta put, index ETFs, held to expiry
 earn  - straddle at the close before an earnings report, closed at the report session's close; per-name persistence
 term  - ATM calendar (short ~30d straddle, long ~58d) held 10 sessions, by front/back IV ratio, ETFs without earnings
 skew  - delta-hedged risk reversal (short 25d put, long 25d call) to expiry, by skew percentile vs its own past year
 box   - box-spread arbitrage on closing quotes and the box's implied rate vs the T-bill, XSP (European) and SPY
 macro - straddle across CPI / Fed decisions vs the same trade on every other session, SPY/QQQ/IWM
  deck-stack exec backend -- python -m engine.experiments.mispricing [vrp earn term skew box macro]"""
import sys
import numpy as np
import pandas as pd
from engine import data, vol
from engine.events import report_sessions
from engine.run import md_table

ETF = ('SPY', 'QQQ', 'IWM')
SECT = ETF + ('GLD', 'XLE', 'XLF', 'XLI', 'XLP', 'XLV')
MEGA = ('AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA')
NOT_STOCK = SECT + ('QLD', 'TQQQ', 'XSP')
RATE = data.fred('DTB3') / 100
K3 = ['date', 'expiration', 'strike']


def wide(tk, spot=True):
    """(date, expiration, strike) quoted on both rights: Cb Ca Pb Pa, raw close S, dte, T, T-bill r."""
    # cached files read directly: data.chain_eod would refetch (and delete) 2026 copies not stamped today
    fs = sorted((data.ROOT / 'chain_eod' / tk).glob('20*.parquet'))
    ch = pd.concat([pd.read_parquet(f) for f in fs if f.stem[:4] != '2026' or f == fs[-1]], ignore_index=True).astype(
        {'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float})
    ch = ch[(ch.ask > 0) & (ch.bid >= 0) & (ch.ask >= ch.bid)].drop_duplicates(K3 + ['right'])   # keep 0-bid legs: big-move exits need them
    side = lambda r, b, a: ch[ch.right == r][K3 + ['bid', 'ask']].rename(columns={'bid': b, 'ask': a})
    w = side('C', 'Cb', 'Ca').merge(side('P', 'Pb', 'Pa'), on=K3)
    w['dte'] = (w.expiration - w.date).dt.days
    w = w[w.dte >= 0]
    w['T'] = w.dte / 365
    w['r'] = w.date.map(RATE.reindex(pd.DatetimeIndex(w.date.unique()).union(RATE.index)).ffill()).fillna(0.0)
    if not spot:
        return w, None
    b = data.bars(tk)
    w['S'] = w.date.map(b.close)
    return w.dropna(subset=['S']), b


def splits(tk):
    return pd.to_datetime(data.splits(tk).execution_date)


def spans_split(sp, d, d1):
    return ((sp > d) & (sp <= d1)).any()


def pick_exp(w, target, lo, hi):
    e = w.loc[w.dte.between(lo, hi), ['date', 'expiration', 'dte']].drop_duplicates()
    e = e.assign(gap=(e.dte - target).abs()).sort_values('gap')
    return e.drop_duplicates('date')[['date', 'expiration']]


def atm(w, picks):
    g = w.merge(picks, on=['date', 'expiration']).reset_index(drop=True)
    return g.loc[(g.strike - g.S).abs().groupby([g.date, g.expiration]).idxmin()].reset_index(drop=True)


def ivs(g):
    """Mid IV of the call and the put on each row."""
    a = [g[c].to_numpy() for c in ('S', 'strike', 'T', 'r')]
    ivc = vol.implied_vol(((g.Cb + g.Ca) / 2).to_numpy(), a[0], a[1], a[2], 'C', a[3])
    ivp = vol.implied_vol(((g.Pb + g.Pa) / 2).to_numpy(), a[0], a[1], a[2], 'P', a[3])
    return ivc, ivp


def hedge(b, d, exp, legs, r):
    """P&L of shares held against the option legs' delta, rebalanced at each close from d to the session before exp.
    legs: (sign, right, strike, sigma); sigma fixed at entry. Daily move from adj closes (no split jumps)."""
    idx = b.index
    i0, i1 = idx.get_loc(d), idx.searchsorted(exp, 'right') - 1
    if i1 <= i0:
        return 0.0
    S = b.close.to_numpy()[i0:i1]
    nxt = b.adj_close.to_numpy()[i0 + 1:i1 + 1] / b.adj_close.to_numpy()[i0:i1]
    T = (exp - idx[i0:i1]).days.to_numpy() / 365
    dlt = sum(s * vol.bs_delta(S, k, T, sig, rt, r) for s, rt, k, sig in legs)
    return float(np.sum(-dlt * S * (nxt - 1)))


def stats(x, years=None, overlap=1):
    """n, mean, t (overlapping trades counted as n/overlap), win %, worst, Sharpe/yr when years is given."""
    x = pd.Series(x).dropna()
    n = len(x)
    out = dict(n=n, mean=x.mean(), t=x.mean() / x.std() * np.sqrt(n / overlap) if n > 2 else np.nan,
               win=(x > 0).mean() * 100, worst=x.min())
    if years:
        out['sharpe'] = x.mean() / x.std() * np.sqrt(n / years)
    return out


def show(title, rows):
    print(f'\n### {title}\n')
    print(md_table(pd.DataFrame(rows).set_index(pd.DataFrame(rows).columns[0]), '.3f'))


# ---------------------------------------------------------------- 1. volatility risk premium on index ETFs

def vrp():
    rows = []
    for tk in ETF:
        w, b = wide(tk)
        w = w[w.dte > 0]
        pk = pick_exp(w, 30, 21, 45).set_index('date').expiration.sort_index()
        t, d = [], pk.index[0]
        while (ds := pk.index[pk.index >= d]).size and pk[ds[0]] <= b.index[-1]:
            d, exp = ds[0], pk[ds[0]]
            g = w[(w.date == d) & (w.expiration == exp)]
            a = g.loc[(g.strike - g.S).abs().idxmin()]
            S, K, r, ST = a.S, a.strike, a.r, b.close.asof(exp)
            ivc, ivp = ivs(g)
            ia = g.index.get_loc(a.name)
            sig = np.nanmean([ivc[ia], ivp[ia]])
            dp = vol.bs_delta(g.S, g.strike, g['T'], np.nan_to_num(ivp, nan=9), 'P', r)
            p = g.iloc[np.argmin(np.abs(dp + 0.25))]
            pay = abs(ST - K)
            hd = hedge(b, d, exp, [(-1, 'C', K, sig), (-1, 'P', K, sig)], r)
            t.append(dict(straddle=(a.Cb + a.Pb - pay) / S * 100, straddle_mid=((a.Cb + a.Ca + a.Pb + a.Pa) / 2 - pay) / S * 100,
                          hedged=(a.Cb + a.Pb - pay + hd) / S * 100, put25=(p.Pb - max(p.strike - ST, 0)) / S * 100,
                          put25_mid=((p.Pb + p.Pa) / 2 - max(p.strike - ST, 0)) / S * 100))
            d = exp
        t = pd.DataFrame(t)
        yrs = (b.index[-1] - pk.index[0]).days / 365
        for c in t:
            rows.append(dict(tk=tk, trade=c, **stats(t[c], yrs)))
    show('vrp: monthly ~30 DTE, one trade at a time, held to expiry (% of spot per trade)', rows)


# ---------------------------------------------------------------- 2 + 6. event straddles (earnings, CPI / Fed)

def event_trades(w, b, pairs, maxdte):
    """pairs: d (entry close), d1 (exit close). Nearest expiry >= d1 within maxdte, ATM strike at d, same contract at d1
    (intrinsic when it expires at d1)."""
    e = w[['date', 'expiration', 'dte']].drop_duplicates().rename(columns={'date': 'd'})
    e = pairs.merge(e, on='d')
    e = e[(e.expiration >= e.d1) & (e.dte <= maxdte)].sort_values('expiration').drop_duplicates('d')
    g = atm(w, e[['d', 'expiration']].rename(columns={'d': 'date'}))
    g = g.merge(e[['d', 'd1']], left_on='date', right_on='d')
    x = w[K3 + ['Cb', 'Ca', 'Pb', 'Pa']].rename(columns={'date': 'd1', 'Cb': 'Cb1', 'Ca': 'Ca1', 'Pb': 'Pb1', 'Pa': 'Pa1'})
    g = g.merge(x, on=['d1', 'expiration', 'strike'], how='left')
    g['S1'] = g.d1.map(b.close)
    ex = g.expiration == g.d1
    c, p = (g.S1 - g.strike).clip(lower=0), (g.strike - g.S1).clip(lower=0)
    for col, v in (('Cb1', c), ('Ca1', c), ('Pb1', p), ('Pa1', p)):
        g.loc[ex, col] = v[ex]
    g = g.dropna(subset=['Cb1', 'S1'])
    m0, m1 = (g.Cb + g.Ca + g.Pb + g.Pa) / 2, (g.Cb1 + g.Ca1 + g.Pb1 + g.Pa1) / 2
    return g.assign(sell=(g.Cb + g.Pb - g.Ca1 - g.Pa1) / g.S * 100, sell_mid=(m0 - m1) / g.S * 100,
                    buy=(g.Cb1 + g.Pb1 - g.Ca - g.Pa) / g.S * 100,
                    ratio=(g.S1 / g.S - 1).abs() / (m0 / g.S), spread=(g.Ca + g.Pa - g.Cb - g.Pb) / g.S * 100)


def ev_row(name, t, **kw):
    return dict(set=name, n=len(t), move_vs_straddle=t.ratio.mean(), spread=t.spread.mean(), sell_mid=t.sell_mid.mean(),
                sell=t.sell.mean(), t_sell=stats(t.sell)['t'], buy=t.buy.mean(), win_sell=(t.sell > 0).mean() * 100, **kw)


def earn():
    names = [n for n in sorted(p.name for p in (data.ROOT / 'chain_eod').iterdir()) if n not in NOT_STOCK]
    out = []
    for tk in names:
        w, b = wide(tk)
        idx = b.index
        e = data.earnings(tk)
        rs = [i for i in report_sessions(zip(e.report_date, e.when), [s.date() for s in idx]) if i > 0 and idx[i - 1] >= w.date.min()]
        sp = splits(tk)
        pairs = pd.DataFrame(dict(d=idx[[i - 1 for i in rs]], d1=idx[rs]))
        pairs = pairs[[not spans_split(sp, a, z) for a, z in zip(pairs.d, pairs.d1)]]
        if len(pairs):
            out.append(event_trades(w, b, pairs, 35).assign(tk=tk))
    t = pd.concat(out).sort_values(['tk', 'd'])
    t['prev'] = t.groupby('tk').sell_mid.transform(lambda s: s.shift().rolling(8, min_periods=4).mean())
    rows = [ev_row('all reports', t), ev_row('mega 7', t[t.tk.isin(MEGA)]), ev_row('other names', t[~t.tk.isin(MEGA)])]
    for y, g in t.groupby(t.d.dt.year):
        rows.append(ev_row(str(y), g))
    show(f'earn: straddle close before report -> close of report session, {t.tk.nunique()} names (% of spot)', rows)
    h = t.dropna(subset=['prev'])
    ic = h[['prev', 'sell_mid']].rank().corr().iloc[0, 1]
    rows = [ev_row('sell when past 8 sold at a profit', h[h.prev > 0]), ev_row('rest (past 8 lost)', h[h.prev <= 0]),
            ev_row('prev in top quartile', h[h.prev > h.prev.quantile(.75)]), ev_row('prev in bottom quartile', h[h.prev < h.prev.quantile(.25)])]
    show(f'earn persistence: trailing mean sell_mid of the name\'s past 4-8 reports (rank IC vs next {ic:.3f})', rows)
    g = t.groupby('tk').agg(n=('sell', 'size'), move_vs_straddle=('ratio', 'mean'), sell_mid=('sell_mid', 'mean'),
                            sell=('sell', 'mean'), buy=('buy', 'mean')).sort_values('sell')
    show('earn per name, best 8 to sell and best 8 to buy (% of spot)', pd.concat([g.tail(8)[::-1], g.head(8)]).reset_index())
    return t


def macro():
    ev = data._cached('events_us', None)
    rows = []
    for tk in ETF:
        w, b = wide(tk)
        idx = b.index[b.index >= w.date.min()]
        pairs = pd.DataFrame(dict(d=idx[:-1], d1=idx[1:]))
        t = event_trades(w, b, pairs, 10)
        for typ in ('CPI', 'Fed Interest Rate Decision'):
            days = pd.to_datetime(ev[ev.type == typ].date)
            rows.append(ev_row(f'{tk} {typ}', t[t.d1.isin(days)]))
        rows.append(ev_row(f'{tk} all other sessions', t[~t.d1.isin(pd.to_datetime(ev.date))]))
    show('macro: straddle close before -> close of the event session, nearest expiry <= 10 DTE (% of spot)', rows)


# ---------------------------------------------------------------- 3. term structure (calendar)

def term(hold=10, tks=ETF + ('GLD',)):
    out = []
    for tk in tks:     # sector SPDRs: back-month closing quotes unusable (0% wins, -5..-9% a trade)
        w, b = wide(tk)
        w = w[w.dte > 0]
        f = atm(w, pick_exp(w, 30, 20, 40))
        bk = pick_exp(w, 58, 45, 60).merge(w, on=['date', 'expiration'])
        g = f.merge(bk, on=['date', 'strike'], suffixes=('', '_b'))
        nxt = pd.Series(b.index[hold:], index=b.index[:-hold])
        g['d1'] = g.date.map(nxt)
        g = g[g.expiration > g.d1]
        sp = splits(tk)
        g = g[[not spans_split(sp, a, z) for a, z in zip(g.date, g.d1)]]
        x = w[K3 + ['Cb', 'Ca', 'Pb', 'Pa']]
        g = g.merge(x.rename(columns={'date': 'd1', 'Cb': 'fCb', 'Ca': 'fCa', 'Pb': 'fPb', 'Pa': 'fPa'}), on=['d1', 'expiration', 'strike'])
        g = g.merge(x.rename(columns={'date': 'd1', 'expiration': 'expiration_b', 'Cb': 'bCb', 'Ca': 'bCa', 'Pb': 'bPb', 'Pa': 'bPa'}),
                    on=['d1', 'expiration_b', 'strike'])
        ivf = np.nanmean(ivs(g), axis=0)
        gb = g[['S', 'strike', 'T_b', 'r', 'Cb_b', 'Ca_b', 'Pb_b', 'Pa_b']].rename(columns=lambda c: c.replace('_b', ''))
        g['ratio'] = ivf / np.nanmean(ivs(gb), axis=0)
        mid = lambda p: (g[p + 'Cb'] + g[p + 'Ca'] + g[p + 'Pb'] + g[p + 'Pa']) / 2
        m0f = (g.Cb + g.Ca + g.Pb + g.Pa) / 2
        m0b = (g.Cb_b + g.Ca_b + g.Pb_b + g.Pa_b) / 2
        g['pnl'] = (g.Cb + g.Pb - g.Ca_b - g.Pa_b - (g.fCa + g.fPa - g.bCb - g.bPb)) / g.S * 100
        g['pnl_mid'] = (m0f - m0b - (mid('f') - mid('b'))) / g.S * 100
        out.append(g.dropna(subset=['ratio']).assign(tk=tk)[['tk', 'date', 'd1', 'expiration', 'expiration_b', 'ratio', 'pnl', 'pnl_mid']])
    t = pd.concat(out)
    rows = []
    for lab, m in [('all', t.ratio > 0), ('ratio < 0.90', t.ratio < .9), ('0.90-1.00', t.ratio.between(.9, 1)),
                   ('1.00-1.10 (inverted)', t.ratio.between(1, 1.1)), ('> 1.10 (inverted)', t.ratio > 1.1)]:
        s = t[m]
        rows.append(dict(bucket=lab, pnl_mid=s.pnl_mid.mean(), **stats(s.pnl, overlap=hold)))
    for tk, s in t.groupby('tk'):
        rows.append(dict(bucket=tk, pnl_mid=s.pnl_mid.mean(), **stats(s.pnl, overlap=hold)))
    show(f'term: short front ~30d / long back ~58d ATM straddle, entered daily, held {hold} sessions, by front/back IV (% of spot)', rows)
    return t


# ---------------------------------------------------------------- 4. skew (delta-hedged risk reversal)

def skew():
    out = []
    for tk in ETF + MEGA:
        w, b = wide(tk)
        w = w[w.dte > 0]
        g = w.merge(pick_exp(w, 30, 20, 40), on=['date', 'expiration'])
        g = g[(g.strike / g.S).between(.7, 1.3)].reset_index(drop=True)
        g['ivc'], g['ivp'] = ivs(g)
        g['dc'] = vol.bs_delta(g.S, g.strike, g['T'], g.ivc.fillna(9), 'C', g.r)
        g['dp'] = vol.bs_delta(g.S, g.strike, g['T'], g.ivp.fillna(9), 'P', g.r)
        pick = lambda m, v: g[m & g[v[0]].notna()].assign(k=lambda x: (x[v[1]] - v[2]).abs()).sort_values('k').drop_duplicates('date').set_index('date')
        p = pick(g.strike < g.S, ('ivp', 'dp', -.25))
        c = pick(g.strike > g.S, ('ivc', 'dc', .25))
        a = g.loc[(g.strike - g.S).abs().groupby(g.date).idxmin()].set_index('date')
        d = p.index.intersection(c.index).intersection(a.index)
        sk = (p.ivp[d] - c.ivc[d]) / ((a.ivc[d] + a.ivp[d]) / 2)
        pct = sk.rolling(252, min_periods=126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
        sp = splits(tk)
        for day in d:
            exp, S, r = p.expiration[day], p.S[day], p.r[day]
            if exp > b.index[-1] or spans_split(sp, day, exp):
                continue
            ST, KP, KC = b.close.asof(exp), p.strike[day], c.strike[day]
            pay = -max(KP - ST, 0) + max(ST - KC, 0)
            hd = hedge(b, day, exp, [(-1, 'P', KP, p.ivp[day]), (1, 'C', KC, c.ivc[day])], r)
            out.append(dict(tk=tk, date=day, skew=sk[day], pct=pct[day], pnl=(p.Pb[day] - c.Ca[day] + pay + hd) / S * 100,
                            pnl_mid=((p.Pb[day] + p.Pa[day] - c.Cb[day] - c.Ca[day]) / 2 + pay + hd) / S * 100))
    t = pd.DataFrame(out)
    rows = []
    for grp, s0 in (('index ETFs', t[t.tk.isin(ETF)]), ('mega 7', t[t.tk.isin(MEGA)])):
        for lab, m in (('all', s0.pnl.notna()), ('skew pct < 1/3', s0.pct < 1 / 3), ('1/3-2/3', s0.pct.between(1 / 3, 2 / 3)),
                       ('> 2/3 (puts richest)', s0.pct > 2 / 3), ('> 0.9', s0.pct > .9)):
            s = s0[m]
            rows.append(dict(set=grp, bucket=lab, skew=s['skew'].mean(), pnl_mid=s.pnl_mid.mean(), **stats(s.pnl, overlap=21)))
    show('skew: short 25d put + long 25d call, ~30 DTE, daily delta hedge, entered daily, held to expiry (% of spot)', rows)


# ---------------------------------------------------------------- 5. box spreads / put-call parity

def box():
    rows = []
    for tk in ('XSP', 'SPY'):
        w, _ = wide(tk, spot=False)
        days = w.date.drop_duplicates().sort_values().iloc[::5]
        w = w[w.dte.between(20, 60) & w.date.isin(days)]
        res = []
        for (d, e), g in w.groupby(['date', 'expiration']):
            fwd = g.strike.iloc[np.argmin(np.abs((g.Cb + g.Ca) - (g.Pb + g.Pa)).to_numpy())]
            g = g[(g.strike / fwd - 1).abs() <= .05]
            if len(g) < 2:
                continue
            K, Cb, Ca, Pb, Pa = (g[c].to_numpy() for c in ('strike', 'Cb', 'Ca', 'Pb', 'Pa'))
            i, j = np.triu_indices(len(K), 1)
            T, r = g['T'].iloc[0], g.r.iloc[0]
            pv = (K[j] - K[i]) * np.exp(-r * T)
            buy = (Ca[i] - Pb[i]) - (Cb[j] - Pa[j])                     # long K1 synthetic, short K2 synthetic
            sell = (Cb[i] - Pa[i]) - (Ca[j] - Pb[j])
            mid = ((Cb + Ca) / 2 - (Pb + Pa) / 2)
            mid = mid[i] - mid[j]
            wide_ = (K[j] - K[i]) >= .02 * fwd
            res.append(pd.DataFrame(dict(buy_arb=(pv - buy) * 100, sell_arb=(sell - pv) * 100,
                                         rate_bp=np.where(wide_ & (mid > 0), (-np.log(mid / (K[j] - K[i])) / T - r) * 1e4, np.nan))))
        x = pd.concat(res)
        rows.append(dict(tk=tk, boxes=len(x), pct_buy_arb=(x.buy_arb > 0).mean() * 100, pct_sell_arb=(x.sell_arb > 0).mean() * 100,
                         pct_arb_over_5usd=((x.buy_arb > 5) | (x.sell_arb > 5)).mean() * 100,
                         median_arb_usd=pd.concat([x.buy_arb[x.buy_arb > 0], x.sell_arb[x.sell_arb > 0]]).median(),
                         median_cost_usd=-(x[['buy_arb', 'sell_arb']].sum(axis=1) / 2).median(),
                         box_rate_minus_tbill_bp=x.rate_bp.median()))
    show('box: every box within +-5% of the forward, 20-60 DTE, every 5th session; arb $ per 1-lot box after the spread', rows)


TESTS = dict(vrp=vrp, earn=earn, term=term, skew=skew, box=box, macro=macro)

if __name__ == '__main__':
    for n in sys.argv[1:] or TESTS:
        TESTS[n]()

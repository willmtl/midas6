"""User's earnings idea: "underdog on top" = buy a call on a liquid, less-known small/mid cap whose last earnings
reaction was very bad; "super star fall" = buy a put on a famous mega cap whose last reaction was strongly positive.
Reaction = close before the report to close of the report session (events.report_sessions). Options: ThetaData EOD,
nearest expiry >= reaction day within 30 DTE, bought at the closing ask before the report, sold at the closing bid of
the reaction day. Universes are today's names (shortcut: survivorship + hindsight on "who is a star", flatters both).
  deck-stack exec backend -- python -m engine.experiments.underdog_superstar"""
import os
import datetime as dt
import numpy as np
import pandas as pd
from engine import data
from engine.events import report_sessions
from engine.run import md_table

UNDERDOG = ('SNAP', 'ETSY', 'RDDT', 'PINS', 'ROKU', 'U', 'AFRM', 'UPST', 'SOFI', 'HOOD', 'CVNA', 'DKNG', 'LYFT',
            'CHWY', 'W', 'PTON', 'FSLY', 'DOCU', 'ZM', 'TWLO', 'OKTA', 'RIVN', 'LCID', 'PLUG', 'ENPH', 'CELH', 'ELF',
            'DUOL', 'HIMS', 'RBLX', 'PATH', 'AI', 'CHPT', 'FUBO', 'BYND', 'GME', 'AMC', 'TTD', 'SQ', 'PYPL')
STAR = ('AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA', 'AMD', 'NFLX', 'AVGO', 'ORCL', 'PLTR', 'CRM',
        'ADBE', 'MU', 'COST', 'LLY', 'UNH')
START = pd.Timestamp('2020-01-01')


def reactions(tk):
    b, e = data.bars(tk), data.earnings(tk)
    idx = b.index
    rs = [i for i in report_sessions(zip(e.report_date, e.when), [s.date() for s in idx]) if i > 0]
    t = pd.DataFrame(dict(d=idx[[i - 1 for i in rs]], d1=idx[rs]))
    t['S'], t['S1'] = t.d.map(b.close), t.d1.map(b.close)
    t['r'] = (t.S1 / t.S - 1) * 100
    t['prev'] = t.r.shift()
    return t.assign(tk=tk).dropna(subset=['prev'])


def chain(tk, d, d1):
    """Closing quotes of every contract with DTE <= 30, sessions d..d1 only (one ThetaData call per report)."""
    def build():
        a, z = d.date(), d1.date()
        df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(
            symbol=tk.replace('.', ''), expiration='*', max_dte=30, start_date=a, end_date=z)), f'chain_evt {tk} {a}')
        if df is None:
            return pd.DataFrame(columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask'])
        df['date'] = pd.to_datetime(df['created' if 'created' in df else 'timestamp']).dt.tz_localize(None).dt.normalize()
        return df[['date', 'expiration', 'strike', 'right', 'bid', 'ask']]
    return data._cached(f'chain_evt/{tk}/{d:%Y%m%d}', build).astype(
        {'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float})


def option_trade(ev, right):
    """Multiples (exit bid / entry ask) for the ATM and ~5% OTM contract of `right`; NaN when unquoted."""
    ch = chain(ev.tk, ev.d, ev.d1)
    ch = ch[(ch.right == right) & (ch.expiration >= ev.d1)]
    c0 = ch[(ch.date == ev.d) & (ch.ask > 0)]
    if c0.empty:
        return {}
    exp = c0.expiration.min()
    c0, c1 = c0[c0.expiration == exp], ch[(ch.date == ev.d1) & (ch.expiration == exp)].set_index('strike').bid
    out = {}
    for lab, k in (('atm', ev.S), ('otm5', ev.S * (1.05 if right == 'C' else 0.95))):
        o = c0.iloc[(c0.strike - k).abs().argmin()]
        intr = max((ev.S1 - o.strike) if right == 'C' else (o.strike - ev.S1), 0)
        x = intr if exp == ev.d1 else c1.get(o.strike, np.nan)
        out[lab] = x / o.ask
    return out


def stock_rows(t, label):
    rows = []
    for lab, m in [('all', t.prev == t.prev), ('prev < 0', t.prev < 0), ('prev <= -5%', t.prev <= -5),
                   ('prev <= -10%', t.prev <= -10), ('prev > 0', t.prev > 0), ('prev >= +5%', t.prev >= 5),
                   ('prev >= +10%', t.prev >= 10)]:
        g = t[m]
        rows.append(dict(group=label, prev=lab, n=len(g), next_mean=g.r.mean(), next_up=(g.r > 0).mean() * 100,
                         up10=(g.r >= 10).mean() * 100, down10=(g.r <= -10).mean() * 100, abs_move=g.r.abs().mean()))
    return rows


def opt_rows(t, label, right):
    rows = []
    for lab, m in [('all', t.prev == t.prev), ('signal', t.sig)]:
        g = t[m]
        for k in ('atm', 'otm5'):
            x = g[k].dropna()
            if x.empty:
                continue
            ret = (x - 1) * 100
            yrs = sorted(g.loc[x.index, 'd'].dt.year.unique())
            by_year = ' '.join(f'{y % 100}:{ret[g.loc[x.index, "d"].dt.year == y].mean():+.0f}' for y in yrs)
            rows.append(dict(group=label, right=right, set=lab, strike=k, n=len(x), mean_ret=ret.mean(),
                             median=ret.median(), t=ret.mean() / ret.std() * np.sqrt(len(x)), win=(x > 1).mean() * 100,
                             x2=(x >= 2).mean() * 100, x5=(x >= 5).mean() * 100, zero=(x < .1).mean() * 100, by_year=by_year))
    return rows


def main():
    ud = pd.concat([reactions(tk) for tk in UNDERDOG], ignore_index=True)
    st = pd.concat([reactions(tk) for tk in STAR], ignore_index=True)
    print(md_table(pd.DataFrame(stock_rows(ud, 'underdog') + stock_rows(st, 'star')), '.2f'))
    ud, st = ud[ud.d >= START].copy(), st[st.d >= START].copy()
    ud['sig'], st['sig'] = ud.prev <= -10, st.prev >= 5
    for t, right in ((ud, 'C'), (st, 'P')):
        o = pd.DataFrame([option_trade(ev, right) for ev in t.itertuples()], index=t.index)
        t[['atm', 'otm5']] = o.reindex(columns=['atm', 'otm5'])
    rows = opt_rows(ud, 'underdog', 'C') + opt_rows(st, 'star', 'P')
    # contrast legs: puts on underdogs, calls on stars (does the side matter or only the size?)
    for t, right in ((ud, 'P'), (st, 'C')):
        x = t[t.sig].copy()
        o = pd.DataFrame([option_trade(ev, right) for ev in x.itertuples()], index=x.index)
        x[['atm', 'otm5']] = o.reindex(columns=['atm', 'otm5'])
        rows += [r for r in opt_rows(x, 'underdog' if t is ud else 'star', right) if r['set'] == 'signal']
    print(md_table(pd.DataFrame(rows), '.2f'))
    sig = pd.concat([ud[ud.sig], st[st.sig]]).sort_values('d')
    _dst = data.ROOT / 'underdog_superstar_trades.csv'
    _tmp = str(_dst) + ".tmp"
    sig.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(f'{dt.datetime.now():%H:%M} done; signal trades in {data.ROOT}/underdog_superstar_trades.csv')


if __name__ == '__main__':
    main()

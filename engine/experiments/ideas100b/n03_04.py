"""New ideas 3 and 4 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26. Weekly 0.20-delta QQQ put from chain_1550 at
15:50, filled at the bid (closed at the ask), cash-secured, settled on the 16:00 close; weekly returns booked in the week
the trade ends, idle days earn 0 (same for every variant).
3: Thursday close-out: if the Friday-entry put's Thursday ask is < 0.05% of spot, buy it back and sell the next-Friday
   (8 DTE) 0.20-delta put that Thursday.
4: in weeks with CPI (Inflation Rate), FOMC decision or payrolls, sell the latest expiry that ends the day before the event
   instead of the Friday expiry that spans it; also the event-spanning trades alone vs the before-event ones."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from puts import *
ch = load('QQQ', 'chain_1550'); ch = ch[ch.right == 'P'].reset_index(drop=True)
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
ch = ch[ch.date.dt.weekday.isin([3, 4])]; ch['dte'] = (ch.expiration - ch.date).dt.days; ch = ch[(ch.dte >= 0) & (ch.dte <= 10)]
cl = px('QQQ', 'close'); cl.index = pd.to_datetime(cl.index); ch = ch[ch.expiration <= cl.index[-1]]
ch['S'] = cl.reindex(ch.date).values; ch['ST'] = cl.reindex(cl.index.union(ch.expiration.unique())).ffill().reindex(ch.expiration).values
ASK = ch[ch.dte == 1].set_index(['date', 'expiration', 'strike']).ask                 # Thursday buy-back quotes
ASK = ASK[~ASK.index.duplicated()]
ch['mid'] = (ch.bid + ch.ask) / 2
ch = ch[(ch.dte >= 1) & (ch.bid > 0.01) & (ch.strike > .8 * ch.S) & (ch.strike < 1.02 * ch.S)].dropna(subset=['S', 'ST'])
T = ch.dte.values / 365; r = TB.reindex(ch.date, method='ffill').fillna(0).values * 252
ch['iv'] = iv(ch.mid.values, ch.S.values, ch.strike.values, T, r); ch['delta'] = bsp(ch.S.values, ch.strike.values, T, ch.iv.values, r)[1]
ch = ch[(ch.iv > .011) & (ch.iv < 3.9)]
p = ch.loc[(ch.delta.abs() - .2).abs().groupby([ch.date, ch.expiration]).idxmin()]
p = p.assign(ret=(p.bid - np.maximum(p.strike - p.ST, 0)) / p.strike).set_index(['date', 'expiration'])
fri = pd.DatetimeIndex(sorted({d for d, _ in p.index if d.weekday() == 4}))
EC = pd.read_parquet('engine/.cache/econ/us_events_2020_2026.parquet')
EV = pd.DatetimeIndex(pd.to_datetime(EC[EC.type.isin(['Inflation Rate', 'Fed Interest Rate Decision', 'Non Farm Payrolls'])].date)
                      .dt.tz_localize(None).dt.normalize().unique()).sort_values()
sh = lambda s: s.mean() / s.std() * 52 ** .5
def show(nm, wk, u):
    e = (1 + wk).cumprod(); y = len(wk) / 52
    print(f"{nm:46s} trades {len(u):3d} CAGR {(e.iloc[-1] ** (1 / y) - 1) * 100:6.2f} Shrp {sh(wk):5.2f} DD {(e / e.cummax() - 1).min() * 100:7.2f}"
          f" | IS {sh(wk[:'2023']):5.2f} OOS {sh(wk['2024':]):5.2f} | drop top 5 wks {sh(wk.drop(wk.nlargest(5).index)):5.2f} | worst wk {wk.min() * 100:6.2f}"
          f" | by year {[round(sh(g), 1) for _, g in wk.groupby(wk.index.year)]}", flush=True)
def put(d, ex): return p.loc[(d, ex)] if (d, ex) in p.index else None
def week7(d):                                                             # expiry nearest 7 DTE from Friday d
    xs = [ex for (dd, ex) in p.loc[d:d].index]
    return min(xs, key=lambda ex: abs((ex - d).days - 7)) if xs else None
def run(nm, close_out=False, pre_event=False):
    wk, i, u, nco = pd.Series(0., fri), 0, [], 0
    while i < len(fri):
        d = fri[i]; ex = week7(d)
        if ex is None: i += 1; continue
        if pre_event and (ev := EV[(EV > d) & (EV <= ex)]).size:
            alt = [e2 for (dd, e2) in p.loc[d:d].index if e2 < ev[0] and (e2 - d).days >= 3]
            if alt: ex = max(alt)
        x = put(d, ex); ret, end = x.ret, ex
        thu = ex - pd.Timedelta(days=1)
        if close_out and ex.weekday() == 4 and (a := ASK.get((thu, ex, x.strike))) is not None and a < .0005 * x.S:
            y = put(thu, ex + pd.Timedelta(days=7))
            if y is not None:
                ret = (x.bid - a) / x.strike; nco += 1
                j = fri.searchsorted(ex); wk.iloc[min(j, len(wk) - 1)] += ret; u.append(ret)
                ret, end = y.ret, ex + pd.Timedelta(days=7)
        j = fri.searchsorted(end)
        if j >= len(fri): break
        wk.iloc[j] += ret; u.append(ret); i = max(j, i + 1)
    show(nm + (f' ({nco} close-outs)' if close_out else ''), wk, u)
run('base: Friday 7 DTE put')
run('3 Thursday close-out under 0.05% of spot', close_out=True)
run('4 event weeks: expiry before the event', pre_event=True)
run('3 + 4', close_out=True, pre_event=True)
# 4 per trade: in event weeks, before-event expiry vs the spanning Friday expiry, same entry day
rows = []
for d in fri:
    ex = week7(d)
    if ex is None: continue
    ev = EV[(EV > d) & (EV <= ex)]
    alt = [e2 for (dd, e2) in p.loc[d:d].index if ev.size and e2 < ev[0] and (e2 - d).days >= 3]
    if alt: a, b = put(d, max(alt)), put(d, ex); rows.append((d, a.ret / a.dte_ if False else a.ret / (max(alt) - d).days, b.ret / (ex - d).days, a.bid / a.strike / (max(alt) - d).days, b.bid / b.strike / (ex - d).days))
q = pd.DataFrame(rows, columns=['d', 'pre_ret_day', 'span_ret_day', 'pre_credit_day', 'span_credit_day']).set_index('d') * 1e4
for c in q: print(f"  4 per trade, bp/day {c:16s} n {len(q)} median {q[c].median():6.2f} mean {q[c].mean():6.2f} p5 {q[c].quantile(.05):7.2f} worst {q[c].min():7.2f}")

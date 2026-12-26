"""New idea 1 (engine/reports/new_ideas_2026-12-26.md): theta-per-day expiry picker, 2026-12-26.
Each Friday 15:50, the 0.20-delta QQQ put in every 1-10 DTE expiry; sell the one with the highest bid / strike / DTE
(fill at bid = mid minus half the spread), vs always the expiry nearest 7 DTE. Held to expiry, cash-secured, settled on the
16:00 close; the next entry is the first Friday on or after expiry. Weekly Friday-to-Friday returns, trade P&L booked in
the week it expires; idle weeks earn 0 (no bills, same for both)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from puts import *
ch = load('QQQ', 'chain_1550'); ch = ch[ch.right == 'P'].reset_index(drop=True)
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
ch = ch[ch.date.dt.weekday == 4]; ch['dte'] = (ch.expiration - ch.date).dt.days; ch = ch[(ch.dte >= 1) & (ch.dte <= 10)]
cl = px('QQQ', 'close'); cl.index = pd.to_datetime(cl.index); ch = ch[ch.expiration <= cl.index[-1]]
ch['S'] = cl.reindex(ch.date).values; ch['ST'] = cl.reindex(cl.index.union(ch.expiration.unique())).ffill().reindex(ch.expiration).values
ch['mid'] = (ch.bid + ch.ask) / 2
ch = ch[(ch.bid > 0.01) & (ch.strike > .8 * ch.S) & (ch.strike < 1.02 * ch.S)].dropna(subset=['S', 'ST'])
T = ch.dte.values / 365; r = TB.reindex(ch.date, method='ffill').fillna(0).values * 252
ch['iv'] = iv(ch.mid.values, ch.S.values, ch.strike.values, T, r); ch['delta'] = bsp(ch.S.values, ch.strike.values, T, ch.iv.values, r)[1]
ch = ch[(ch.iv > .011) & (ch.iv < 3.9)]
p = ch.loc[(ch.delta.abs() - .2).abs().groupby([ch.date, ch.expiration]).idxmin()]      # one 0.20-delta put per expiry
p = p.assign(ret=(p.bid - np.maximum(p.strike - p.ST, 0)) / p.strike, cpd=p.bid / p.strike / p.dte)
fri = pd.DatetimeIndex(sorted(p.date.unique()))
def run(nm, choose):
    wk, i, used = pd.Series(0., fri), 0, []
    while i < len(fri):
        x = p[p.date == fri[i]]; x = choose(x)
        j = fri.searchsorted(x.expiration)                         # first Friday on or after expiry
        if j >= len(fri): break
        wk.iloc[j] += x.ret; used.append(x); i = max(j, i + 1)
    u = pd.DataFrame(used); e = (1 + wk).cumprod(); y = len(wk) / 52
    sh = lambda s: s.mean() / s.std() * 52 ** .5
    print(f"{nm:34s} trades {len(u):3d} CAGR {(e.iloc[-1] ** (1 / y) - 1) * 100:6.2f} Shrp {sh(wk):5.2f} DD {(e / e.cummax() - 1).min() * 100:7.2f}"
          f" | IS {sh(wk[:'2023']):5.2f} OOS {sh(wk['2024':]):5.2f} | drop top 5 wks {sh(wk.drop(wk.nlargest(5).index)):5.2f}"
          f" | worst {u.ret.min() * 100:6.2f} assigned {(u.ST < u.strike).mean() * 100:4.1f}% | DTE used {u.dte.value_counts().sort_index().to_dict()}")
run('always nearest 7 DTE', lambda x: x.loc[(x.dte - 7).abs().idxmin()])
run('highest credit per day (1-10 DTE)', lambda x: x.loc[x.cpd.idxmax()])
run('highest credit per day (4-10 DTE)', lambda x: x[x.dte >= 4].loc[x[x.dte >= 4].cpd.idxmax()] if (x.dte >= 4).any() else x.loc[(x.dte - 7).abs().idxmin()])
run('always shortest (1-3 DTE, else 7)', lambda x: x[x.dte <= 3].loc[x[x.dte <= 3].dte.idxmin()] if (x.dte <= 3).any() else x.loc[(x.dte - 7).abs().idxmin()])

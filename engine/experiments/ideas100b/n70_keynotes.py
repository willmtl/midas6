"""New idea 70 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: product-launch keynotes (Apple September event, Nvidia GTC
spring keynote, Google I/O). Two questions:
 (a) implied vs realized: on the close before the keynote, the ATM straddle (chain_eod, 16:15 mid) of the first expiry on or
     after the keynote day, over spot = implied move; realized = |close at that expiry / spot - 1|. Control = the same
     measure from the same weekday one and two weeks before the keynote (no event). Ratio realized / implied < 1 = sell premium.
 (b) sell-the-news drift: host stock and QQQ from the keynote-day close (the event is known intraday; entry at its close)
     over 1 / 5 / 20 sessions, host minus QQQ; plus the run-up (close 10 sessions before -> close before).
Dates: hand list (press calendars). Chains cover 2020+, drift uses bars back to 2015."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100'); import puts as P
from puts import *
exec(open('engine/experiments/ideas100b/evh.py').read())
EV = {'AAPL': ['2015-09-09', '2016-09-07', '2017-09-12', '2018-09-12', '2019-09-10', '2020-09-15', '2021-09-14', '2022-09-07',
               '2023-09-12', '2024-09-09', '2025-09-09'],
      'NVDA': ['2016-04-05', '2017-05-10', '2018-03-27', '2019-03-18', '2020-05-14', '2021-04-12', '2022-03-22', '2023-03-21',
               '2024-03-18', '2025-03-18'],
      'GOOGL': ['2016-05-18', '2017-05-17', '2018-05-08', '2019-05-07', '2021-05-18', '2022-05-11', '2023-05-10', '2024-05-14',
                '2025-05-20']}
pd.set_option('display.width', 250)


def straddle(ch, cl, d):
    """ATM straddle on session d for the first expiry >= d + 0 days; returns implied, realized, dte."""
    x = ch[ch.date == d]
    if x.empty or d not in cl.index: return None
    S = cl[d]; x = x[x.expiration > d]
    if x.empty: return None
    e = x.expiration.min(); x = x[x.expiration == e]
    k = x.strike.iloc[(x.strike - S).abs().argmin()]; x = x[x.strike == k]
    if set(x.right) != {'C', 'P'}: return None
    m = ((x.bid + x.ask) / 2).sum()
    ie = cl.index.searchsorted(e); 
    if ie >= len(cl) or cl.index[ie] != e: return None
    return dict(imp=m / S, real=abs(cl.iloc[ie] / S - 1), dte=(e - d).days)


rows, ctl, drift = [], [], []
for tk, ds in EV.items():
    ch = P.load(tk, 'chain_eod'); ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
    cl = P.px(tk, 'close'); cl.index = pd.to_datetime(cl.index)
    for d in ds:
        d = pd.Timestamp(d); i = cl.index.searchsorted(d)
        if i >= len(cl): continue
        pre = cl.index[i - 1]
        o = straddle(ch, cl, pre)
        if o: o.update(tk=tk, d=d); rows.append(o)
        for wb in (1, 2):
            dd = cl.index[cl.index.searchsorted(pre - pd.Timedelta(weeks=wb))]
            o = straddle(ch, cl, dd)
            if o: o.update(tk=tk, d=d); ctl.append(o)
        for t2 in (tk, 'QQQ'):
            r = evret(t2, d, hs=(1, 5, 20), bm='QQQ' if t2 != 'QQQ' else None, lag=1)
            s = pxc(t2); j = s.index.searchsorted(d)
            if r: r.update(host=tk, run=s.iloc[j - 1] / s.iloc[j - 11] - 1, day=s.iloc[j] / s.iloc[j - 1] - 1); drift.append(r)
R, Cn, D = pd.DataFrame(rows), pd.DataFrame(ctl), pd.DataFrame(drift)
for X in (R, Cn): X['ratio'] = X.real / X.imp; X['sell'] = X.imp - X.real        # straddle seller P&L / spot (mid fills)
print("(a) keynote-week ATM straddle (close before the keynote), first expiry on/after it")
print(R[['tk', 'd', 'dte', 'imp', 'real', 'ratio']].to_string(float_format=lambda v: f"{v:.3f}"))
evtable("keynote straddle seller P&L / spot (implied - realized)", R, ['sell'])
evtable("control: same weekday 1 and 2 weeks earlier", Cn, ['sell'])
print(f"  median ratio realized/implied: keynote {R.ratio.median():.2f} (n {len(R)}), control {Cn.ratio.median():.2f} (n {len(Cn)})")
print("\n(b) drift from the keynote-day close")
H = D[D.tk != 'QQQ']; Q = D[D.tk == 'QQQ']
evtable("host: keynote-day return (close before -> keynote close), not tradable after the fact", H.assign(day=H.day), ['day'])
evtable("host minus QQQ after the keynote close", H, ['x1', 'x5', 'x20'])
evtable("host raw", H, ['r5', 'r20'])
evtable("QQQ raw after any keynote close", Q, ['r1', 'r5', 'r20'])
evtable("host run-up into the keynote (10 sessions, raw)", H, ['run'])
for tk in EV: print("  " + ann(f"{tk} x20 (host - QQQ, 20 sessions)", H[H.host == tk].x20))
print("\n  control for (b): host minus QQQ over every 5-session window of the same years (unconditional drift)")
q = pxc('QQQ')
for tk, ds in EV.items():
    s = pxc(tk); yrs = sorted({pd.Timestamp(d).year for d in ds})
    x5 = (s.shift(-5) / s - 1) - (q.reindex(s.index).shift(-5) / q.reindex(s.index) - 1)
    x5 = x5[x5.index.year.isin(yrs)].dropna()
    k = H[H.host == tk].x5.dropna()
    print(f"    {tk}: all windows med {x5.median():+.2%} hit {(x5 > 0).mean():.0%} (n {len(x5)}) | after keynote med {k.median():+.2%} hit {(k > 0).mean():.0%} (n {len(k)})")

"""New idea 2 (engine/reports/new_ideas_2026-12-26.md): intraday implied-volatility spike entry for the weekly put,
2026-12-26. Data: chain5m/QQQ (5-minute quotes, whole day) for Fridays whose file holds the expiry 5-9 DTE; spot = open of
the QQQ 5-minute bar starting at the quote time (bars5m). chain1m only covers 15:25-16:00 and 0DTE, so 5-minute
granularity is used (the idea asked for 1m; a spike is detected up to 5 minutes late).
ATM IV per bar = Black-Scholes IV of the put nearest spot (mid). Reference = the 10:00 bar. Rule: sell the 0.20-delta put
(delta from each strike's own IV at that bar) at the bid at the first bar from 10:05 to 15:45 whose ATM IV is >= 1.10x the
10:00 level; if none, at the 15:50 bar. Base: the 15:50 bar of the same file. Both cash-secured, settled at intrinsic on
the expiry's 16:00 close. Also thresholds 1.05x and 1.15x; control: a fixed 11:00 entry every Friday."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
fs = []
for f in sorted(glob.glob(f'{C}chain5m/QQQ/*.parquet')):
    b = os.path.basename(f)[:-8].split('_')
    if len(b) != 2: continue
    d, e = pd.Timestamp(b[0]), pd.Timestamp(b[1])
    if d.weekday() == 4 and 5 <= (e - d).days <= 9: fs.append((d, e, f))
fs = sorted({d: (d, e, f) for d, e, f in sorted(fs, key=lambda x: -abs((x[1] - x[0]).days - 7))}.values())
say(f'Friday 5m files with a 5-9 DTE expiry: {len(fs)} ({fs[0][0].date()} .. {fs[-1][0].date()})')
TH = (1.05, 1.10, 1.15)
rows = []
for d, e, f in fs:
    bf = f'{C}bars5m/QQQ/{d.date()}.parquet'
    ST = settle('QQQ', d, e)
    if not os.path.exists(bf) or np.isnan(ST): continue
    q = pd.read_parquet(f); q = q[(q.right == 'P') & (q.bid > 0) & (q.ask > q.bid)].copy()
    bar = pd.read_parquet(bf).open
    q['tm'] = q.timestamp.dt.strftime('%H:%M')
    bar.index = bar.index.strftime('%H:%M')
    q['S'] = bar.reindex(q.tm).values
    q = q.dropna(subset=['S'])
    q = q[(q.strike > .85 * q.S) & (q.strike < 1.05 * q.S)]
    if not len(q): continue
    exp_t = pd.Timestamp(e.date()).tz_localize('America/New_York') + pd.Timedelta(hours=16)
    T = ((exp_t - q.timestamp).dt.total_seconds() / 86400 / 365).values
    r = float(TB.asof(d)) * 252 if d >= TB.index[0] else 0.0
    q['mid'] = (q.bid + q.ask) / 2
    q['iv'] = ivs(q.mid.values, q.S.values, q.strike.values, T, r, np.full(len(q), -1))
    q['delta'] = bs(q.S.values, q.strike.values, T, q.iv.values, r, np.full(len(q), -1))[1]
    q = q[(q.iv > .02) & (q.iv < 3.5)]
    q['dk'] = (q.strike - q.S).abs()
    atm = q.loc[q.groupby('tm').dk.idxmin()].set_index('tm').iv
    if '10:00' not in atm.index or '15:50' not in atm.index: continue
    def sell(tm):
        x = q[q.tm == tm]; x = x[x.bid > .01]
        if not len(x): return None
        k = x.loc[(x.delta.abs() - .2).abs().idxmin()]
        return dict(ret=(k.bid - max(k.strike - ST, 0)) / k.strike, cred=k.bid / k.strike, S=k.S, K=k.strike, tm=tm)
    b0 = sell('15:50')
    if b0 is None: continue
    c11 = sell('11:00') or b0
    row = dict(d=d, base=b0['ret'], base_c=b0['cred'], iv10=atm['10:00'], iv1550=atm['15:50'], S1550=b0['S'], r11=c11['ret'], c11=c11['cred'])
    win = atm[(atm.index > '10:00') & (atm.index <= '15:45')]
    for th in TH:
        hit = win[win >= th * atm['10:00']]
        s = sell(hit.index[0]) if len(hit) else None
        if s is None: s = b0; spike = False
        else: spike = True
        row.update({f'r{th}': s['ret'], f'c{th}': s['cred'], f'spk{th}': spike, f'tm{th}': s['tm'], f'S{th}': s['S']})
    rows.append(row)
X = pd.DataFrame(rows).set_index('d')
say(f'Fridays usable: {len(X)}')
show('base: 0.20d put at 15:50 (5m chain)', X.base)
for th in TH:
    m = X[f'spk{th}']
    show(f'spike entry, ATM IV >= {th:.2f}x 10:00 level', X[f'r{th}'], f' | spike days {m.sum()} ({m.mean()*100:.0f}%)')
    if m.sum():
        dc = (X[f'c{th}'] - X.base_c)[m] * 1e4; dr = (X[f'r{th}'] - X.base)[m] * 1e4
        say(f"    spike days: credit vs 15:50 median {dc.median():+6.1f} bp (spike better {(dc > 0).mean()*100:.0f}%) | P&L vs 15:50 median "
            f"{dr.median():+6.1f} bp p10 {dr.quantile(.1):+7.1f} p90 {dr.quantile(.9):+7.1f} sum {dr.sum()/100:+6.2f}% | IS sum {dr[:'2023'].sum()/100:+6.2f}% "
            f"OOS sum {dr['2024':].sum()/100:+6.2f}% | spot at entry vs 15:50 median {((X[f'S{th}'] / X.S1550 - 1)[m] * 100).median():+5.2f}%")
        say(f"    spike-day P&L: spike entry worst {X.loc[m, f'r{th}'].min()*100:6.2f}% p10 {X.loc[m, f'r{th}'].quantile(.1)*100:6.2f}% | "
            f"15:50 entry worst {X.loc[m, 'base'].min()*100:6.2f}% p10 {X.loc[m, 'base'].quantile(.1)*100:6.2f}% | entry time median "
            f"{pd.Series(X.loc[m, f'tm{th}']).sort_values().iloc[m.sum() // 2]}")
# control: a fixed 11:00 entry every Friday (time-of-day effect without the IV trigger)
show('control: 0.20d put at 11:00 every Friday', X.r11)
for th in TH:
    m = X[f'spk{th}']; dc = (X.c11 - X.base_c) * 1e4; dr = (X.r11 - X.base) * 1e4
    say(f"    11:00 vs 15:50, {th:.2f}x non-spike days: credit median {dc[~m].median():+6.1f} bp, P&L median {dr[~m].median():+6.1f} bp sum {dr[~m].sum()/100:+6.2f}% | "
        f"spike days: 11:00 credit median {dc[m].median():+6.1f} bp, P&L sum {dr[m].sum()/100:+6.2f}%")
# cross-check base against the chain_1550 15:50 snapshot for the same Fridays
P = byday(chain('QQQ', dmax=12, lo=.75, hi=1.02, rights='P'))
alt = {}
for d, e, f in fs:
    if d in X.index and d in P:
        x = by_delta(P[d], e, 'P', .2, .01)
        if x is not None: alt[d] = (x.bid - max(x.name - settle('QQQ', d, e), 0)) / x.name
show('check: same Fridays, chain_1550 15:50 put', pd.Series(alt))
save('ideas100b_02_ivspike', 'New idea 2: intraday implied-volatility spike entry for the weekly put (2026-12-26)', 'VERDICT')

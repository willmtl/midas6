"""TEST A: 4% rule (pullback10) trades split by buyback yield known before the signal. Rules fixed before looking at returns:
 cutoff = d_in - 15 calendar days; only facts filed strictly before it; per period the latest version filed before it.
 cash = last fiscal year + current YTD - prior-year YTD, tag PaymentsForRepurchaseOfCommonStock, else PaymentsForRepurchaseOfEquity. If the operating
 cash flow shows a newer period than the buyback tag, or a needed YTD piece is missing -> unknown. USD facts only. Explicit zero = zero. A negative payment is a filing sign error: absolute value used.
 shares = dei cover-page count <= 200 days old; if missing, or < 70% of weighted diluted shares (= only one share class), weighted diluted.
 market value = shares x real splits up to the price date x unsplit-adjusted close on the last session before the cutoff. Spin-off ratios Yahoo
 stores as splits are undone in the price and not applied to shares.
 heavy = yield >= top-tercile cut of the known IS trades. IS = d_in <= 2023-12-31, OOS = 2024+."""
import json, numpy as np, pandas as pd, pathlib
H = pathlib.Path('engine/experiments/buyback_verify'); C = H / 'cache'; M = json.load(open(H / 'cik_map.json'))
AL = {'FB_old': 'META', 'FISV_old': 'FISV', 'FI': 'FISV', 'CHK': 'EXE'}
T = pd.read_csv('engine/reports/swing_borrow_split_rows.csv', parse_dates=['d_in', 'd_out'])
T = T[T.entry == 'pullback10'].reset_index(drop=True)
F, P, NEG = {}, {}, []
def facts(t):
    c = M.get(t)
    if c not in F:
        f = C / f'sec/facts_{c}.json'; F[c] = json.load(open(f)) if f.exists() else None
    return F[c]
def tab(j, ns, tag, unit, cut):
    v = j['facts'].get(ns, {}).get(tag, {}).get('units', {}).get(unit)
    if not v: return None
    d = pd.DataFrame(v); d['filed'] = pd.to_datetime(d.filed); d['end'] = pd.to_datetime(d.end); d = d[d.filed < cut]
    if 'start' in d: d['start'] = pd.to_datetime(d.start)
    if not len(d): return None
    d = d.sort_values('filed', kind='stable').drop_duplicates([c for c in ('start', 'end') if c in d], keep='last')
    if 'start' in d: d['days'] = (d.end - d.start).dt.days + 1
    return d
near = lambda s, d, k=10: (s - d).abs() <= pd.Timedelta(days=k)
OCF = ('NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations')
def ttm(j, cut):
    ref = [x for x in (tab(j, 'us-gaap', o, 'USD', cut) for o in OCF) if x is not None]
    last = max(x.end.max() for x in ref) if ref else pd.NaT
    why = 'no buyback tag in USD'
    for tag in ('PaymentsForRepurchaseOfCommonStock', 'PaymentsForRepurchaseOfEquity'):
        d = tab(j, 'us-gaap', tag, 'USD', cut)
        if d is None: continue
        if (d.val < 0).any(): NEG.append((j['entityName'], tag, int((d.val < 0).sum()))); d = d.assign(val=d.val.abs())   # a payment filed with a minus sign
        fy = d[d.days.between(350, 380)]
        if not len(fy): why = 'no fiscal-year value'; continue
        y = fy.sort_values('end').iloc[-1]; end = y.end; v = y.val; parts = f"FY to {y.end:%Y-%m-%d} {y.val/1e9:.2f}B"
        cur = d[near(d.start, y.end + pd.Timedelta(days=1)) & (d.end > y.end) & (d.days < 350)].sort_values('end')
        if len(cur):
            u = cur.iloc[-1]; pr = d[near(d.start, y.start) & near(d.end, u.end - pd.Timedelta(days=364)) & (d.days < 350)].sort_values('end')
            if not len(pr): why = 'prior-year YTD missing'; continue
            v += u.val - pr.iloc[-1].val; end = u.end; parts += f" + YTD {u.end:%Y-%m-%d} {u.val/1e9:.2f}B - {pr.iloc[-1].val/1e9:.2f}B"
        if pd.notna(last) and (last - end).days > 10: why = 'buyback tag older than the latest cash-flow statement'; continue
        if (cut - end).days > 480: why = 'stale'; continue
        return v, end, parts, 'ok'
    return np.nan, pd.NaT, '', why
def px(t):
    a = AL.get(t, t)
    if a not in P:
        f = C / f'pxa/{a}.parquet'; b = pd.read_parquet(f) if f.exists() else None
        if b is not None: b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
        P[a] = b
    return P[a]
def real(r):
    q = r if r >= 1 else 1 / r; return abs(q - round(q)) < 1e-6 or abs(q - 1.5) < 1e-6
def row(r):
    o = dict(cut=r.d_in - pd.Timedelta(days=15), y=np.nan, cash=np.nan, mv=np.nan, why='ok', parts='', shsrc=''); j = facts(r.t); b = px(r.t); cut = o['cut']
    if j is None: return {**o, 'why': 'no SEC company facts'}
    v, end, o['parts'], why = ttm(j, cut); o['cash'] = v
    if why != 'ok': return {**o, 'why': why}
    if b is None or b.index[0] >= cut: return {**o, 'why': 'no Yahoo price'}
    i = b.index.searchsorted(cut) - 1; pdte = b.index[i]
    if (cut - pdte).days > 7: return {**o, 'why': 'no Yahoo price'}
    sp = b['Stock Splits']; sp = sp[sp > 0]
    raw = b.Close.iloc[i] * np.prod([x for k, x in sp.items() if k > pdte])
    adj = lambda d0: np.prod([x for k, x in sp.items() if d0 < k <= pdte and real(x)])
    s = tab(j, 'dei', 'EntityCommonStockSharesOutstanding', 'shares', cut); w = tab(j, 'us-gaap', 'WeightedAverageNumberOfDilutedSharesOutstanding', 'shares', cut)
    sd = sw = None
    if s is not None:
        z = s.sort_values('end').iloc[-1]
        if (cut - z.end).days <= 200 and z.val > 0: sd = z.val * adj(z.end)
    if w is not None:
        z = w[w.days < 120].sort_values('end'); z = z if len(z) and (cut - z.end.iloc[-1]).days <= 200 else w.sort_values('end'); z = z.iloc[-1]
        if (cut - z.end).days <= 200 and z.val > 0: sw = z.val * adj(z.filed)      # diluted counts are restated for splits known at filing
    if sd and sw and sd / sw < .7: o['shsrc'] = f'diluted (dei/diluted {sd/sw:.2f})'; n = sw
    elif sd: o['shsrc'] = 'dei'; n = sd
    elif sw: o['shsrc'] = 'diluted'; n = sw
    else: return {**o, 'why': 'no share count'}
    o['mv'] = n * raw; o['y'] = v / o['mv']; o['raw'] = raw; o['sh'] = n
    return o
T = pd.concat([T, pd.DataFrame([row(r) for r in T.itertuples()])], axis=1); T['IS'] = T.d_in <= '2023-12-31'
if __name__ == '__main__':
    print("companies with a payment filed as negative:", sorted(set(NEG)))
    print("trades", len(T), "| status:", T.why.value_counts().to_dict()); print("unknown names:", {w: sorted(g.t.unique()) for w, g in T[T.why != 'ok'].groupby('why')})
    print("share source:", T[T.why == 'ok'].shsrc.str.split(' ').str[0].value_counts().to_dict(), "| dei replaced:", T[T.shsrc.str.contains('dei/')][['t', 'shsrc']].drop_duplicates('t').values.tolist())
    print("\nHAND CHECK (last trade of each)")
    for t in ('NVDA', 'AAPL', 'GOOG', 'GOOGL', 'JPM', 'BAC', 'META'):
        g = T[(T.t == t) & (T.why == 'ok')]
        for r in g.tail(1).itertuples(): print(f" {t} cutoff {r.cut:%Y-%m-%d}: {r.parts} = {r.cash/1e9:.2f}B; {r.sh/1e9:.3f}B sh ({r.shsrc}) x ${r.raw:.2f} = {r.mv/1e9:.0f}B; yield {100*r.y:.2f}%")
    T.drop(columns=['IS']).to_csv(H / 'test_a_features.csv', index=False)

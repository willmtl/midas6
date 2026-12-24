# List 12 #41-49 (rates and credit), share/ETF-level tests on daily FRED + ETF bars; options priced only if a share
# effect survives OOS. `python -m engine.experiments.rates_credit_l12 <idea>`, idea in
# breakeven_shape clo_loans hedged_ust muni_shock belly_move dealer_inventory lqd_credit.
# Output saved as engine/reports/<idea>.txt. Events non-overlapping (>= 10 sessions apart); thresholds past-only
# (rolling quantile of the previous 2 years, shifted). IS before 2017 unless the data starts later (then a mid split).
import sys, io, gzip, base64, json, urllib.request, numpy as np, pandas as pd
import engine.data as D
# Optional extra args NAME=<gzip+base64 file>: FRED csv / NY Fed json fetched elsewhere (both time out from the backend container).
FEED = {a.split('=', 1)[0]: gzip.decompress(base64.b64decode(a.split('=', 1)[1])) for a in sys.argv[2:]}

def fred_raw(s):
    if s not in FEED:
        return D.fred(s)
    t = FEED[s].decode().split('\n')
    if t[0].startswith('observation_date'):
        f = pd.read_csv(io.StringIO(FEED[s].decode()), na_values='.'); f = f.set_index(pd.to_datetime(f.iloc[:, 0])).iloc[:, 1]
    else:  # compact form: first weekday, then one value per weekday (blank = holiday)
        f = pd.Series(pd.to_numeric(t[1:], errors='coerce'), pd.bdate_range(t[0], periods=len(t) - 1))
    return f.astype(float).ffill()

def curve(kind='yield'):
    # Treasury daily par curve (kind 'yield') or real par curve (kind 'real_yield'), 2004+, from home.treasury.gov
    # (reachable where FRED is not). Columns like '2 Yr', '5 YR'; normalized to upper case.
    fr = []
    for y in range(2004, pd.Timestamp.now().year + 1):
        u = (f'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all'
             f'?type=daily_treasury_{kind}_curve&field_tdr_date_value={y}')
        fr.append(pd.read_csv(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())))
    c = pd.concat(fr); c.index = pd.to_datetime(c.pop('Date'), format='%m/%d/%Y'); c.columns = c.columns.str.upper()
    return c.sort_index()

def nyfed_rate(path):  # NY Fed reference rate (e.g. secured/sofr, unsecured/effr), daily percent
    j = json.load(urllib.request.urlopen(f'https://markets.newyorkfed.org/api/rates/{path}/search.json?startDate=2016-01-01&endDate=2030-01-01', timeout=60))
    return pd.Series({pd.Timestamp(r['effectiveDate']): float(r['percentRate']) for r in j['refRates']}).sort_index()

def px(*tks, start='2004-01-01'):
    p = pd.concat({t: D.bars(t, start=start)['adj_close'] for t in tks}, axis=1)
    p.index = pd.to_datetime(p.index).tz_localize(None).normalize()
    return p.dropna()

def fred(s, idx):
    f = fred_raw(s); f.index = pd.to_datetime(f.index).tz_localize(None)
    return f.reindex(idx).ffill()

def q(x, p, win=504):  # past-only rolling quantile
    return x.rolling(win, min_periods=win // 2).quantile(p).shift(1)

def events(flag, gap=10):
    out, last = [], -gap
    for i, (d, f) in enumerate(flag.items()):
        if f and i - last >= gap:
            out.append(d); last = i
    return pd.DatetimeIndex(out)

def fwd(s, h):
    return s.shift(-h) / s - 1

def stats(name, r, split):
    """r: Series of per-event outcomes (%); lines per half with median, win, sum, sum without top 10%."""
    rows = []
    for nm, sel in (('IS', r.index < split), ('OOS', r.index >= split)):
        x = (r[sel].dropna() * 100)
        if len(x) == 0:
            rows.append(f'| {name} | {nm} | 0 | | | | |'); continue
        k = max(1, int(round(len(x) * .1)))
        rows.append(f'| {name} | {nm} | {len(x)} | {x.median():+.2f} | {(x > 0).mean():.0%} | {x.sum():+.1f} | '
                    f'{x.sort_values().iloc[:-k].sum():+.1f} |')
    return rows

HEAD = ['| group / measure | half | n | median % | win | sum % | sum without top 10% |', '|---|---|---|---|---|---|---|']

def breakeven_shape():
    # Near-term inflation expectations jump (5y breakeven 5d change in the top tenth) while the 5y5y forward barely
    # moves (|5d change| <= 3bp); control = DGS10 5d rise in the top tenth. Outcomes: IEF, TLT 10d; TLT minus IEF.
    # Breakevens from the Treasury nominal and real par curves (FRED T5YIE / T5YIFR equivalents): 5y5y = 2 x BE10 - BE5.
    p = px('IEF', 'TLT'); n, r = curve(), curve('real_yield')
    be = lambda m: (n[f'{m} YR'] - r[f'{m} YR']).reindex(p.index).ffill()
    be5, y10 = be(5), n['10 YR'].reindex(p.index).ffill(); f55 = 2 * be(10) - be5
    d5, df, dy = be5.diff(5), f55.diff(5), y10.diff(5)
    sig = events((d5 >= q(d5, .9)) & (df.abs() <= .03))
    ctl = events(dy >= q(dy, .9))
    out = [f'events: signal {len(sig)}, rate-rise control {len(ctl)}', *HEAD]
    for nm, E in (('signal', sig), ('rate-rise control', ctl), ('all sessions', p.index[::10])):
        for t in ('IEF', 'TLT'):
            out += stats(f'{nm} {t} 10d', fwd(p[t], 10).reindex(E), '2017')
        out += stats(f'{nm} TLT-IEF 10d', (fwd(p.TLT, 10) - fwd(p.IEF, 10)).reindex(E), '2017')
    return out

def clo_loans():
    # AAA CLO prices fall (JAAA 5d return in the bottom tenth of the past year) while leveraged loans hold (BKLN 5d >= 0).
    # Outcome: BKLN 10/21d later; control: JAAA drops where BKLN also fell.
    p = px('JAAA', 'BKLN', start='2020-10-01'); r5 = p.pct_change(5)
    drop = r5.JAAA <= q(r5.JAAA, .1, 252)
    sig, ctl = events(drop & (r5.BKLN >= 0)), events(drop & (r5.BKLN < 0))
    out = [f'events: signal {len(sig)}, both fell {len(ctl)} ({p.index[0]:%Y-%m}..)', *HEAD]
    for nm, E in (('JAAA down, BKLN holds', sig), ('both fell', ctl), ('all sessions', p.index[::10])):
        for h in (10, 21):
            out += stats(f'{nm} BKLN {h}d', fwd(p.BKLN, h).reindex(E), '2024')
    return out

def hedged_ust():
    # Monthly covered-interest-parity proxy for FX-forward history: a JPY (EUR) investor's hedged UST 10y =
    # DGS10 - (US 3m - JP (EZ) 3m interbank). Spread vs the investor's domestic 10y; residual of its monthly change
    # after the DGS10 change (expanding OLS, past only). Outcome: IEF next-month return when the residual is in
    # the top / bottom fifth (past-only quantile).
    m = lambda s: fred_raw(s).resample('ME').last()
    us3, y10 = m('IR3TIB01USM156N'), curve()['10 YR'].resample('ME').last()
    ief = px('IEF').IEF.resample('ME').last(); nxt = ief.shift(-1) / ief - 1
    out = [*HEAD]
    for cc, b3, l10 in (('JPY', 'IR3TIB01JPM156N', 'IRLTLT01JPM156N'), ('EUR', 'IR3TIB01EZM156N', 'IRLTLT01DEM156N')):
        sp = (y10 - (us3 - m(b3)) - m(l10)).dropna()
        df = pd.concat({'ds': sp.diff(), 'dy': y10.diff()}, axis=1).dropna()
        res = pd.Series(np.nan, df.index)
        for i in range(36, len(df)):
            h = df.iloc[:i]; b = np.polyfit(h.dy, h.ds, 1)
            res.iloc[i] = df.ds.iloc[i] - np.polyval(b, df.dy.iloc[i])
        hi, lo = res >= q(res, .8, 60), res <= q(res, .2, 60)
        for nm, sel in (('hedged yield up vs domestic', hi), ('hedged yield down', lo), ('all months', res.notna())):
            out += stats(f'{cc} {nm} IEF next month', nxt.reindex(res[sel].index), '2018')
    return out

def muni_shock():
    # Muni underperformance vs duration-matched Treasuries: MUB 5d return minus rolling 1y beta x IEF 5d return in the
    # bottom tenth (past 2y). Outcome: the same residual and MUB raw over 10/21d (convergence = positive).
    p = px('MUB', 'IEF', start='2008-01-01'); r1 = p.pct_change()
    beta = (r1.MUB.rolling(252).cov(r1.IEF) / r1.IEF.rolling(252).var()).shift(1)
    res5 = p.MUB.pct_change(5) - beta * p.IEF.pct_change(5)
    sig = events(res5 <= q(res5, .1))
    out = [f'events {len(sig)} ({p.index[0]:%Y-%m}..)', *HEAD]
    for nm, E in (('muni shock', sig), ('all sessions', p.index[::10])):
        for h in (10, 21):
            out += stats(f'{nm} MUB-hedged {h}d', (fwd(p.MUB, h) - beta * fwd(p.IEF, h)).reindex(E), '2017')
            out += stats(f'{nm} MUB {h}d', fwd(p.MUB, h).reindex(E), '2017')
    return out

def belly_move():
    # Intermediate yields move vs both wings: fly = DGS7 - (DGS2 + DGS30)/2, 5d change in the top / bottom tenth.
    # Control: plain DGS10 5d change in its top / bottom tenth. Outcome: IEF 10d.
    p = px('IEF'); n = curve(); y = {f'DGS{m}': n[f'{m} YR'].reindex(p.index).ffill() for m in (2, 7, 10, 30)}
    fly = (y['DGS7'] - (y['DGS2'] + y['DGS30']) / 2).diff(5); d10 = y['DGS10'].diff(5)
    out = [*HEAD]
    for nm, x in (('belly', fly), ('10y', d10)):
        for side, f in (('up', x >= q(x, .9)), ('down', x <= q(x, .1))):
            E = events(f)
            out += stats(f'{nm} {side} (n {len(E)}) IEF 10d', fwd(p.IEF, 10).reindex(E), '2017')
    out += stats('all sessions IEF 10d', fwd(p.IEF, 10).reindex(p.index[::10]), '2017')
    return out

def dealer_inventory():
    # NY Fed primary-dealer Treasury coupon positions due > 7y (weekly, Wednesday as-of; series break 2022: >11y split
    # into 11-21y and >21y). Signal: 4-week change in the top fifth (past 2y) AND financing worse
    # (SOFR minus EFFR rose over 4 weeks; SOFR starts 2018-04, so the financing filter only exists from then).
    # Control: TLT 4-week trend down alone.
    # Outcome: TLT 1 and 4 weeks after the release (as-of + 9 days, the following Thursday-ish publish lag).
    g = lambda k: pd.Series({pd.Timestamp(r['asofdate']): pd.to_numeric(r['value'], errors='coerce') for r in json.loads(
        FEED.get(k) or urllib.request.urlopen(f'https://markets.newyorkfed.org/api/pd/get/{k}.json', timeout=60).read())['pd']['timeseries']})
    inv = (g('PDPOSGSC-G7L11') + g('PDPOSGSC-G11').combine_first(g('PDPOSGSC-G11L21') + g('PDPOSGSC-G21'))).dropna()
    p = px('TLT', start='2012-01-01').TLT
    fin20 = (nyfed_rate('secured/sofr') - nyfed_rate('unsecured/effr')).reindex(p.index).ffill().diff(20)
    rel = inv.index + pd.Timedelta(days=9)
    keep = rel <= p.index[-1]
    pub = p.index[p.index.searchsorted(rel[keep])]
    w = pd.DataFrame({'inv4': inv.diff(4)[keep].values, 'fin4': fin20.reindex(pub).values}, index=pub)
    w = w[~w.index.duplicated()]
    hi = w.inv4 >= q(w.inv4, .8, 104)
    trend = p.pct_change(20).reindex(w.index) < 0
    out = [f'weekly releases {len(w)} ({w.index[0]:%Y-%m}..), signal weeks {int((hi & (w.fin4 > 0)).sum())}', *HEAD]
    for nm, sel in (('inventory up + financing worse', hi & (w.fin4 > 0)), ('inventory up alone', hi),
                    ('TLT 4w trend down alone', trend), ('both + trend down', hi & (w.fin4 > 0) & trend),
                    ('all weeks', w.inv4.notna())):
        E = events(sel.reindex(p.index, fill_value=False), gap=5)
        for h in (5, 20):
            out += stats(f'{nm} TLT {h}d', fwd(p, h).reindex(E), '2022')
    return out

def lqd_credit():
    # Credit spreads start tightening: BAA10Y 10d change <= -10bp while its 10d change 10 sessions earlier was >= 0.
    # Outcomes over 21d: LQD alone vs LQD minus rolling-1y beta x IEF (credit leg; the share proxy for an LQD call
    # spread paired with a duration-matched Treasury put spread).
    p = px('LQD', 'IEF'); r1 = p.pct_change(); s = fred('BAA10Y', p.index)
    beta = (r1.LQD.rolling(252).cov(r1.IEF) / r1.IEF.rolling(252).var()).shift(1)
    d10 = s.diff(10); sig = events((d10 <= -.10) & (d10.shift(10) >= 0))
    out = [f'events {len(sig)}', *HEAD]
    for nm, E in (('tightening starts', sig), ('all sessions', p.index[::10])):
        out += stats(f'{nm} LQD 21d', fwd(p.LQD, 21).reindex(E), '2017')
        out += stats(f'{nm} LQD-hedged 21d', (fwd(p.LQD, 21) - beta * fwd(p.IEF, 21)).reindex(E), '2017')
    return out

if __name__ == '__main__':
    name = sys.argv[1]
    out = globals()[name]()
    print('\n'.join(out))

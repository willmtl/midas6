"""Kalshi ideas (2026-12-26): 12-25 #88 CPI distribution vs option-implied CPI-day move (straddle vs iron fly), #90 NYC
high-temperature markets (calibration; NOAA forecast part blocked), 12-26 #82 Kalshi CPI mean vs consensus -> TLT / QQQ.
#89 / #84 need KXINX / KXNASDAQ100 (still downloading) -> blocked-pending, nothing run.
CPI distribution: threshold markets 'MoM CPI > k' (CPI-* 2021-24, KXCPI 2024+), hourly candle mid at or before 20:00 UTC on
the session before release (<= 72 h stale), survival made monotone; mass at 0.1 steps -> mean, std.
Consensus: EODHD econ calendar 'Inflation Rate' mom estimate. Release day = market close_time date.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/n_kalshi.py"""
import sys, glob
sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
K = C + 'kalshi_hist/'

def mids(c):
    c = c.copy(); ok = (c.yes_bid > 0) & (c.yes_ask > 0) & (c.yes_ask < 1)
    c['m'] = np.where(ok, (c.yes_bid + c.yes_ask) / 2, c['last']); c['ts'] = pd.to_datetime(c.t, unit='s', utc=True)
    return c.dropna(subset=['m'])

def last_before(c, tick, ts, stale_h=72):
    x = c[(c.ticker == tick) & (c.ts <= ts)]
    if not len(x) or (ts - x.ts.iloc[-1]) > pd.Timedelta(hours=stale_h): return np.nan
    return x.m.iloc[-1]

# ---------------- CPI distribution ----------------
mk = pd.read_parquet(K + 'markets_KXCPI.parquet'); cd = mids(pd.read_parquet(K + 'candles_KXCPI.parquet'))
cd = cd.sort_values('ts')
mk['k'] = mk.ticker.str.extract(r'-T(-?[\d.]+)$')[0].astype(float)
mk['rel'] = pd.to_datetime(mk.close_time).dt.tz_convert(None).dt.normalize()
DAYS = pd.to_datetime(px('SPY').index)
ec = pd.read_parquet(C + 'econ/us_events_2020_2026.parquet')
ec = ec[(ec.type == 'Inflation Rate') & (ec.comparison == 'mom')].copy(); ec['d'] = pd.to_datetime(ec.date).dt.normalize()
ec = ec.drop_duplicates('d').set_index('d')
rows = []
for ev, g in mk.dropna(subset=['k']).groupby('event_ticker'):
    rel = g.rel.iloc[0]; i = DAYS.searchsorted(rel)
    if i < 1 or i >= len(DAYS) or DAYS[i] != rel: continue
    d0 = DAYS[i - 1]; ts = pd.Timestamp(d0).tz_localize('UTC') + pd.Timedelta(hours=20)
    g = g.sort_values('k'); S = np.array([last_before(cd, t, ts) for t in g.ticker])
    ok = ~np.isnan(S)
    if ok.sum() < 3: continue
    k = g.k.values[ok]; S = np.minimum.accumulate(np.clip(S[ok], 0, 1))
    vals = np.r_[k[0], k + .1]; prob = np.r_[1 - S[0], S[:-1] - S[1:], S[-1]]; prob = np.clip(prob, 0, None); prob /= prob.sum()
    mu = (vals * prob).sum(); sd = np.sqrt(((vals - mu) ** 2 * prob).sum())
    e = ec.loc[rel] if rel in ec.index else None
    rows.append(dict(ev=ev, rel=rel, d0=d0, n=ok.sum(), mu=mu, sd=sd, act=pd.to_numeric(g.expiration_value.astype(str).str.rstrip('%'), errors='coerce').iloc[0],
                     cons=e.estimate if e is not None else np.nan))
CP = pd.DataFrame(rows).set_index('rel').sort_index()
CP['h'] = np.where(CP.index.year <= 2023, 'IS 2021-23', 'OOS 2024+')
say(f'CPI releases with a Kalshi distribution the day before: {len(CP)} ({CP.index.min():%Y-%m}..{CP.index.max():%Y-%m}); with consensus {CP.cons.notna().sum()}')
say(f'Kalshi mean error vs actual: median abs {(CP.mu - CP.act).abs().median():.3f}; consensus median abs error {(CP.cons - CP.act).abs().median():.3f}; Kalshi sd median {CP.sd.median():.3f}')

# ---- 12-26 #82 Kalshi mean vs consensus -> TLT / QQQ, close(session before) -> close(release day) ----
say('\n#82 Kalshi CPI mean minus consensus: below = < -0.03 pp (softer than consensus); buy close of the session before, sell close on release day')
X = CP.dropna(subset=['cons']).copy(); X['dv'] = X.mu - X.cons
for tk in ('TLT', 'QQQ'):
    c = px(tk); c.index = pd.to_datetime(c.index)
    X[tk] = [c.get(r, np.nan) / c.get(d0, np.nan) - 1 for r, d0 in zip(X.index, X.d0)]
X['sur'] = X.act - X.cons
say(f'does the gap predict the surprise (actual - consensus)? corr {X.dv.corr(X.sur):+.2f}; sign agreement when |gap| >= .03 and surprise != 0: '
    f'{(np.sign(X.dv) == np.sign(X.sur))[(X.dv.abs() >= .03) & (X.sur != 0)].mean():.2f} (n {((X.dv.abs() >= .03) & (X.sur != 0)).sum()})')
for h, g in [('all', X)] + list(X.groupby('h')):
    for tk in ('TLT', 'QQQ'):
        lo, oth = g[g.dv < -.03][tk], g[g.dv >= -.03][tk]
        say(f'#82 {h:10s} {tk}: below n {len(lo):2d} median {lo.median()*100:+.2f}% mean {lo.mean()*100:+.2f}% hit {(lo > 0).mean():.2f} ex best 2 mean {lo.drop(lo.nlargest(2).index).mean()*100:+.2f}%'
            f' | other n {len(oth):2d} median {oth.median()*100:+.2f}% hit {(oth > 0).mean():.2f} | all CPI days median {g[tk].median()*100:+.2f}%')
say('#82 per release (below only): ' + ' '.join(f'{r:%y%m}:{v*100:+.1f}' for r, v in X[X.dv < -.03].TLT.items()))

# ---- 12-25 #88 straddle vs iron fly on QQQ, entry 15:50 session before, exit 15:50 release day ----
say('\n#88 QQQ: long ATM straddle (buy at ask) vs long iron fly (sell ATM straddle at bid, buy 0.10-delta wings at ask); nearest expiry on/after release day;'
    ' exit 15:50 release day at bid/ask (intrinsic on the release close if a quote is missing). Choose straddle when Kalshi sd / option implied move is above its expanding median (first 6 releases: none)')
def qday(tk, d):
    f = sorted(glob.glob(f'{C}chain_1550/{tk}/{d.year}*.parquet'))
    if not f: return None
    x = pd.read_parquet(f[-1], columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask'], filters=[('date', '==', pd.Timestamp(d))])
    x = x[(x.bid > 0) & (x.ask > 0)]; return x.set_index(['expiration', 'strike', 'right']).sort_index() if len(x) else None
res = []
for rel, e in CP.iterrows():
    d0 = e.d0; S0 = spot('QQQ', d0); q0, q1 = qday('QQQ', d0), qday('QQQ', rel)
    if q0 is None or q1 is None or S0 != S0: continue
    exs = q0.index.get_level_values(0).unique(); exs = exs[exs >= rel]
    if not len(exs): continue
    ex = exs.min(); g = q0.loc[ex].reset_index()
    T = max((ex - d0).days, .5) / 365; g['mid'] = (g.bid + g.ask) / 2; cp = np.where(g.right == 'C', 1, -1)
    g['dl'] = bs(S0, g.strike.values, T, ivs(g.mid.values, S0, g.strike.values, T, .03, cp), .03, cp)[1]
    K0 = g.strike.iloc[(g.strike - S0).abs().argmin()]
    try:
        c0 = g[(g.strike == K0) & (g.right == 'C')].iloc[0]; p0 = g[(g.strike == K0) & (g.right == 'P')].iloc[0]
        wc = g[(g.right == 'C') & (g.strike > K0)]; wc = wc.loc[(wc.dl - .10).abs().idxmin()]
        wp = g[(g.right == 'P') & (g.strike < K0)]; wp = wp.loc[(wp.dl.abs() - .10).abs().idxmin()]
    except (IndexError, ValueError, KeyError): continue
    S1 = spot('QQQ', rel)
    def out(L, side):   # side +1: we sell it back at the bid; -1: we buy it back at the ask
        k = (ex, L.strike, L.right)
        if k in q1.index: q = q1.loc[k]; q = q.iloc[0] if isinstance(q, pd.DataFrame) else q; return q.bid if side > 0 else q.ask
        return max(S1 - L.strike, 0) if L.right == 'C' else max(L.strike - S1, 0)
    deb = c0.ask + p0.ask; st = (out(c0, 1) + out(p0, 1)) / deb - 1
    cred = c0.bid + p0.bid - wc.ask - wp.ask; width = max(wc.strike - K0, K0 - wp.strike)
    fly = (cred - (out(c0, -1) + out(p0, -1) - out(wc, 1) - out(wp, 1))) / (width - cred) if width > cred > 0 else np.nan
    res.append(dict(rel=rel, im=deb / S0, mv=S1 / S0 - 1, st=st, fly=fly, ratio=e.sd / (deb / S0), dte=(ex - d0).days))
R = pd.DataFrame(res).set_index('rel')
R['med'] = R.ratio.expanding().median().shift(); R.loc[R.index[:6], 'med'] = np.nan
R['pick'] = np.where(R.ratio > R.med, R.st, np.where(R.med.notna(), R.fly, np.nan))
R['h'] = np.where(R.index.year <= 2023, 'IS 2021-23', 'OOS 2024+')
say(f'#88 releases with QQQ quotes: {len(R)}; implied move median {R.im.median()*100:.2f}%, realised |move| median {R.mv.abs().median()*100:.2f}%, expiry dte median {R.dte.median():.0f}')
def line(lbl, s):
    s = s.dropna()
    if len(s) < 3: return say(f'{lbl:40s} n {len(s)}')
    say(f'{lbl:40s} n {len(s):2d} median {s.median()*100:+6.1f}% mean {s.mean()*100:+6.1f}% hit {(s > 0).mean():.2f} ex best 3 mean {s.drop(s.nlargest(3).index).mean()*100:+6.1f}% worst {s.min()*100:+6.1f}%')
for h, g in [('all', R[R.med.notna()])] + list(R[R.med.notna()].groupby('h')):
    line(f'#88 {h} chosen by Kalshi sd / implied', g.pick); line(f'#88 {h} always straddle', g.st); line(f'#88 {h} always iron fly', g.fly)
hi = R.ratio > R.med
say(f'#88 check: straddle return when ratio high vs low: median {R.st[hi].median()*100:+.1f}% vs {R.st[~hi & R.med.notna()].median()*100:+.1f}%; corr(ratio, |move| / implied) {R.ratio.corr(R.mv.abs() / R.im):+.2f}')

# ---- 12-25 #90 NYC high temperature: calibration of the evening-before price ----
say('\n#90 NYC daily high (KXHIGHNY, bucket / tail markets with strike_type): price = last hourly mid at or before 04:00 UTC on the event day'
    ' (midnight New York); fee 0.07 * p * (1 - p) per contract (Kalshi taker formula) + nothing else; payoff at resolution')
mh = pd.read_parquet(K + 'markets_KXHIGHNY.parquet'); mh = mh[mh.strike_type.notna() & mh.result.isin(['yes', 'no'])].copy()
ch = mids(pd.read_parquet(K + 'candles_KXHIGHNY.parquet')).sort_values('ts')
mh['day'] = pd.to_datetime(mh.event_ticker.str.extract(r'-(\d{2}[A-Z]{3}\d{2})$')[0], format='%y%b%d', errors='coerce')
mh = mh.dropna(subset=['day']); mh['ts'] = (mh.day + pd.Timedelta(hours=4)).dt.tz_localize('UTC')
q = mh[['ticker', 'ts']].sort_values('ts'); q['ts'] = q.ts.astype('datetime64[ns, UTC]')
cc = ch[['ticker', 'ts', 'm']].rename(columns={'ts': 'cts'}); cc['cts'] = cc.cts.astype('datetime64[ns, UTC]')
q['ticker'] = q.ticker.astype(object); cc['ticker'] = cc.ticker.astype(object)
z = pd.merge_asof(q, cc.sort_values('cts'), left_on='ts', right_on='cts', by='ticker')
z = z[(z.ts - z.cts) < pd.Timedelta(hours=24)]
mh = mh.merge(z[['ticker', 'm']], on='ticker'); mh['y'] = (mh.result == 'yes').astype(float)
mh['paid'] = mh.m + .07 * mh.m * (1 - mh.m); mh['r'] = mh.y / mh.paid - 1
mh['h'] = np.where(mh.day.dt.year <= 2023, 'IS 2021-23', 'OOS 2024+')
say(f'#90 NYC markets priced: {len(mh)} on {mh.day.nunique()} days ({mh.day.min():%Y-%m-%d}..{mh.day.max():%Y-%m-%d})')
for (a, b) in ((.02, .10), (.10, .25), (.25, .50), (.50, .75), (.75, .90), (.90, .98)):
    for h, g in mh[mh.m.between(a, b - 1e-9)].groupby('h'):
        e = g.groupby('day').r.mean()
        say(f'#90 band {a:.2f}-{b:.2f} {h:10s} n {len(g):5d} hit {g.y.mean()*100:5.1f}% vs paid {g.paid.mean()*100:5.1f}c edge {(g.y - g.paid).mean()*100:+5.2f}c'
            f' | per day mean {e.mean()*100:+6.1f}% median {e.median()*100:+6.1f}% ex best 10 days {e.drop(e.nlargest(10).index).mean()*100:+6.1f}%')
fav = mh.loc[mh.groupby('event_ticker').m.idxmax()]
for h, g in fav.groupby('h'):
    say(f'#90 buy the top-priced bucket each day {h:10s} n {len(g):4d} price median {g.m.median():.2f} hit {g.y.mean():.2f} edge {(g.y - g.paid).mean()*100:+.2f}c ret mean {g.r.mean()*100:+.1f}% by year '
        + ' '.join(f'{y}:{(gg.y - gg.paid).mean()*100:+.1f}c' for y, gg in g.groupby(g.day.dt.year)))
save('ideas100b_25-88-90_26-82_kalshi', 'Kalshi CPI and NYC temperature ideas (12-25 #88 #90, 12-26 #82; #89 #84 blocked-pending)', 'see report')

"""Polymarket history helpers for the prediction-market ideas (12-25 #91-92, 12-26 #79-87), 2026-12-26.
M: closed markets that have a price history (engine/.cache/polymarket_hist; first outcome token = YES for Yes/No markets),
   with yes (1/0 from the final outcome_prices, NaN if not cleanly resolved), T = min(end_date, closed_time) (scheduled end;
   early-resolved markets close before it), cat (keyword class of question + event title; the API category is empty after 2022).
PX: token, ts (UTC), p: 12-hour price points (data-api v2 buckets), sorted.
at(tokens, times): last price at or before each time (NaN if none, or if the last point is more than 36 h older)."""
import glob, json
import numpy as np, pandas as pd
C = 'engine/.cache/'
CATS = [('crypto', r'bitcoin|\bbtc\b|ethereum|\beth\b|solana|\bsol\b|\bxrp\b|doge|crypto|token|airdrop|\bfdv\b|up or down|memecoin|binance|coinbase|microstrategy'),
        ('economy', r'\bfed\b|fomc|interest rate|\bcpi\b|inflation|\bgdp\b|recession|unemployment|jobs report|tariff|s&p|nasdaq|dow jones|stock|earnings|\beps\b|\bipo\b|treasury|oil price|crude|gold|powell|rate cut|market cap|largest company'),
        ('politics', r'election|elected|president|senate|house|governor|trump|biden|harris|nominee|nomination|primary|prime minister|parliament|cabinet|impeach|\bvote\b|mayor|democrat|republican|congress|supreme court|minister|chancellor|putin|zelensky|netanyahu|ceasefire|war\b|invade|strike on|israel|iran|ukraine|russia|china|tiktok|doge cut|executive order|pardon|deport'),
        ('sports', r'\bvs\.?\b|\bbeat\b|\bnba\b|\bnfl\b|\bmlb\b|\bnhl\b|\bufc\b|fifa|premier league|la liga|serie a|bundesliga|champions league|world cup|super bowl|stanley cup|world series|tennis|wimbledon|grand prix|\bf1\b|o/u|spread|win on 20|finals|playoffs|mvp|draft|olympic|match|game \d|series|tournament|open\b|cricket|boxing|fight')]

def cat(s):
    s = s.lower()
    for k, p in CATS:
        if pd.Series([s]).str.contains(p, regex=True).iloc[0]: return k
    return 'other'

def _cat_vec(s):
    s = s.str.lower(); out = pd.Series('other', s.index)
    for k, p in reversed(CATS): out[s.str.contains(p, regex=True)] = k
    return out

def load():
    m = pd.read_parquet(C + 'polymarket_hist/markets.parquet')
    m['tok'] = m.clob_token_ids.str.extract(r'\["?(\d+)')[0]
    PX = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(C + 'polymarket_hist/prices/*.parquet')))
    PX = PX.drop_duplicates(['token', 't']); PX['ts'] = pd.to_datetime(PX.t, unit='s', utc=True)
    PX = PX.sort_values(['token', 'ts']).reset_index(drop=True)
    m = m[m.tok.isin(set(PX.token))].copy()
    op = m.outcome_prices.map(lambda s: json.loads(s) if isinstance(s, str) and s.startswith('[') else [])
    f0 = op.map(lambda v: float(v[0]) if len(v) == 2 else np.nan); f1 = op.map(lambda v: float(v[1]) if len(v) == 2 else np.nan)
    m['yes'] = np.where((f0 == 1) & (f1 == 0), 1., np.where((f0 == 0) & (f1 == 1), 0., np.nan))
    m['T'] = m[['end_date', 'closed_time']].min(axis=1)
    m['cat'] = _cat_vec(m.question.fillna('') + ' | ' + m.event_title.fillna(''))
    m['yn'] = m.outcomes.str.lower().str.contains('yes')
    return m.reset_index(drop=True), PX

def at(PX, tokens, times, stale_h=36):
    q = pd.DataFrame({'token': np.asarray(tokens).astype(str), 'ts': pd.to_datetime(times, utc=True), 'i': np.arange(len(tokens))}).dropna()
    q = q.sort_values('ts'); px = PX[['token', 'ts', 'p']].rename(columns={'ts': 'pts'}).astype({'token': object}).sort_values('pts')
    q['token'] = q.token.astype(object); q['ts'] = q.ts.astype('datetime64[ns, UTC]'); px['pts'] = px.pts.astype('datetime64[ns, UTC]')
    r = pd.merge_asof(q, px, left_on='ts', right_on='pts', by='token', direction='backward')
    r.loc[(r.ts - r.pts) > pd.Timedelta(hours=stale_h), 'p'] = np.nan
    out = np.full(len(tokens), np.nan); out[r.i.to_numpy()] = r.p.to_numpy(); return out

def first_ts(PX):
    return PX.groupby('token').ts.min()

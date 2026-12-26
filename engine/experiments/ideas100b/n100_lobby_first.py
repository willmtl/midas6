"""New idea 100 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: first-time lobbying registrants (regulatory trouble)
-> drift 20-120 sessions. Data: engine/.cache/lobbying/lda_filings.parquet (Senate LDA, quarterly reports with spend
>= $500k only, 2015Q1 .. 2019Q1 so far; the full fetch is still in progress).
'First time' here = the first quarter a client shows up among the >= $500k filings, with 2015 as the warm-up year (a
client seen in 2015 is an existing lobbyist). So this is really "first big lobbying quarter", not first registration.
Event date = dt_posted (when the filing became public). Clients matched to listed tickers by normalized name against
SEC company_tickers. Matched control: existing (already-seen) lobbyists' filings posted in the same quarter (same data,
same timing), and SPY. Forward 20 / 60 / 120 sessions, minus SPY. All events are 2016-2019 (in sample only)."""
import re, sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True
L = pd.read_parquet('engine/.cache/lobbying/lda_filings.parquet')
L['posted'] = pd.to_datetime(L.dt_posted, utc=True).dt.tz_convert(None).dt.normalize()
L = L.sort_values('posted')
T = pd.read_parquet('engine/.cache/sec_xbrl/company_tickers.parquet')
STOP = r'\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LLC|LP|LTD|PLC|HOLDINGS?|GROUP|THE|AND|OF|AMERICA|USA|U S|NA|N A|SERVICES)\b'


def norm(x):
    x = re.sub(r'[^A-Z0-9 ]', ' ', str(x).upper().replace('&', ' AND '))
    return re.sub(r'\s+', ' ', re.sub(STOP, ' ', x)).strip()


T['k'] = T.name.map(norm); T = T[T.k.str.len() >= 3].drop_duplicates('k')
tk = dict(zip(T.k, T.ticker))
L['k'] = L.client.map(norm); L['tk'] = L.k.map(tk)
first = L.groupby('client_id').posted.min()
L['is_first'] = L.posted.eq(L.client_id.map(first)) & (L.posted >= '2016-01-01')
fq = L[L.is_first].drop_duplicates('client_id')
ex = L[~L.is_first & (L.posted >= '2016-01-01')].drop_duplicates(['client_id', 'quarter_end'])
print(f"filings {len(L)}, clients {L.client_id.nunique()}, matched to a ticker {L.dropna(subset=['tk']).client_id.nunique()}")
print(f"first big-lobbying quarters 2016+: {len(fq)}, with ticker {fq.tk.notna().sum()}; existing-lobbyist filings 2016+ with ticker {ex.tk.notna().sum()}")
print("  first-time listed names:", ', '.join(f"{r.tk}({r.posted.date()})" for r in fq.dropna(subset=['tk']).itertuples()))


def study(D):
    rows = []
    for r in D.dropna(subset=['tk']).itertuples():
        e = evret(r.tk, r.posted, hs=(20, 60, 120), bm='SPY', lag=1)
        if e: rows.append(e)
    return pd.DataFrame(rows)


A, B = study(fq), study(ex)
for c in ('x20', 'x60', 'x120'):
    print("  " + ann(f"first-time  {c:4s}", A[c]) + "\n  " + ann(f"existing    {c:4s}", B[c]))
if len(A) > 10:
    for c in ('x60', 'x120'):
        s = A[c].dropna().sort_values()
        print(f"  first-time {c} without the 3 best and 3 worst: med {s.iloc[3:-3].median():+.2%} hit {(s.iloc[3:-3] > 0).mean():.0%} (n {len(s) - 6})")

"""New idea 78 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Rule 10b5-1 plan adoptions / terminations disclosed under
Item 408 in 10-Q / 10-K (2023 ->). Data: EDGAR full-text search hits (fetch_10b51.py -> engine/.cache/edgar/rule10b51/hits.parquet).
Phrase noise: 'terminated a Rule 10b5-1 trading arrangement' is inside the standard negative boilerplate ('none of our
directors or officers adopted or terminated a Rule 10b5-1 trading arrangement'), so the 'term' hits are mostly firms with
NO plan activity; a clean termination set cannot be built from phrase hits alone. 'adopted a Rule 10b5-1 trading
arrangement' is mostly real adoptions (the boilerplate says 'adopted or terminated').
Test: firms whose filing has an adoption hit vs the same quarter's term-only filers (control, mostly 'no activity'),
drift 5 / 20 / 60 sessions minus SPY from the close after the file date. Per half: 2023-24 vs 2025+, and per quarter."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
H = pd.read_parquet('engine/.cache/edgar/rule10b51/hits.parquet')
H['file_date'] = pd.to_datetime(H.file_date)
T = pd.read_parquet('engine/.cache/sec_xbrl/company_tickers.parquet').drop_duplicates('cik')
H = H.merge(T[['cik', 'ticker']], on='cik', how='left')
ad = H[H.phrase == 'adopt'].drop_duplicates('accession'); te = H[H.phrase == 'term'].drop_duplicates('accession')
te = te[~te.accession.isin(ad.accession)]
print(f"hits: adopt {len(ad)} filings ({ad.ticker.notna().sum()} with ticker), term-only {len(te)} ({te.ticker.notna().sum()} with ticker)")


def study(D, cap=None):
    rows = []
    D = D.dropna(subset=['ticker'])
    if cap: D = D.sample(min(cap, len(D)), random_state=0)
    for r in D.itertuples():
        e = evret(r.ticker, r.file_date, hs=(5, 20, 60), bm='SPY', lag=1)
        if e and np.isfinite(e.get('x5', np.nan)): rows.append(e)
    return pd.DataFrame(rows)


A = study(ad); C = study(te, cap=4000)
print(f"priced: adopt {len(A)}, control {len(C)}")
for E in (A, C): E['h'] = np.where(E.d < '2025-01-01', '2023-24', '2025+')
for c in ('x5', 'x20', 'x60'):
    for h in ('2023-24', '2025+'):
        a, b = A.loc[A.h == h, c], C.loc[C.h == h, c]
        print("  " + ann(f"adopt   {c:3s} {h}", a) + "\n  " + ann(f"control {c:3s} {h}", b))
print("\nper quarter, x20 median (adopt vs control, n):")
for E in (A, C): E['q'] = E.d.dt.to_period('Q')
for q in sorted(A.q.unique()):
    a, b = A.loc[A.q == q, 'x20'].dropna(), C.loc[C.q == q, 'x20'].dropna()
    print(f"  {q}: adopt {a.median():+6.2%} (n {len(a):3d}) vs control {b.median():+6.2%} (n {len(b):4d})")

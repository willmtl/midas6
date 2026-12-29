# Buyback ideas in the rebuilt main model
Copy these scripts beside model.py, in.pkl and btc.csv from ../luk-pullback/main-model, then run each with `<midas6 checkout> in.pkl btc.csv` (pandas, pyarrow).
Results: skip_full.txt (skip filter), heavy_full.txt (4% sizing), size_full.txt (which buybacks), duplicates_full.txt.
LATE 0 = correct dates, LATE 1 = the repo's one-session-late booking. Columns: all, 2020-23, 2024+, without 10 best days (CAGR, Sharpe, max drawdown).
flagged.txt: events with an 8%+ run-up (R) or a sector-explained gap (S), from Yahoo prices and SEC sector codes; unknown events are kept, not skipped.
Limits: stand-in model, bull call sleeve missing (4% weight).

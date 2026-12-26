# New ideas 2026-12-25, SEC-data ideas 55, 56, 73, 98 (2026-12-26)

Script: `engine/experiments/ideas100b/sec_macro.py` (raw output `engine/reports/ideas100b_sec_macro.txt`).
Data: SEC XBRL frames (not point-in-time: quarter values used 45 days after period end, fiscal-year values 90 days after),
`def14a_pledge.parquet`, MSTR companyfacts, current SEC ticker list (survivorship bias: dead names are missing).
Universe for cross-sections: top 1000 by 60-day median dollar volume, price >= $5. IS = before 2024, OOS = 2024+.

| Idea | Verdict | Key numbers |
|---|---|---|
| 55 Insider share pledging (avoid filter) | REFUTED | flagged names vs EW universe -0.08%/mo t -0.7 (IS +0.04, OOS -0.57 t -1.9); dropping them gains +0.00%/mo (OOS +0.04 t 2.0); EW ex-flagged 11.6% / 0.73 = EW universe 11.6% / 0.73 |
| 56 Bitcoin-treasury mNAV switch (MSTR vs BTC) | NEAR-MISS (thin, stale data) | mNAV <= 1.5 -> MSTR else BTC: 43.8% / 0.80 / -65.0% vs MSTR hold 31.4% / 0.72 / -80.3% and BTC 16.1% / 0.53; OOS 21.6% vs 17.7% MSTR; ex best 10 months -46.0% vs -63.1%; only 45 months, IS on-months n 9 |
| 73 BDC NAV discount (deepest discount) | REFUTED (thin data) | lowest price/NAV tercile 2022-03+: -0.21%/mo vs EW BDCs (IS +0.01, OOS -0.28), ex best 10 -1.22; quintile 2025+: -0.92%/mo |
| 98 Semiconductor inventory days (falling -> SMH) | REFUTED | SMH when inventory days fall 10.0% / 0.60 / -31.9% vs SMH hold 27.8% / 0.97 / -40.0%; next-month SMH on vs off: IS +1.99 vs +2.50, OOS +1.81 vs +4.31 |

## 55 Insider share pledging
Flag = company filed a DEF 14A mentioning share pledging in the last 12 months (54 of ~833 names flagged per month).
- Any mention: flagged names -0.08%/mo (med -0.06, t -0.7); IS +0.04, OOS -0.57 (t -1.9); ex worst 10 months +0.11.
  Universe minus flagged vs universe: +0.00%/mo (IS -0.00, OOS +0.04 t 2.0), ex best 10 months -0.009.
- Variant 2, "shares pledged" phrase only (30 names/month): -0.01%/mo; OOS -0.26 t -0.8.
- 2 variants. Only the OOS period hints at underperformance; IS is flat. Not worth a filter.
- Caveats: full-text hits include anti-pledging policy language ("directors may not pledge"); search returns ~230-310
  filers a year (cap), so coverage is partial.

## 56 Bitcoin-treasury mNAV (MSTR)
- BTC held from XBRL `CryptoAssetNumberOfUnits` only at year-ends 2022-2025 and quarter ends 2026 (132,500 -> 847,666).
  Between those points holdings are stale, so mNAV overstates in 2024-2025 when MSTR bought weekly. Market cap from weighted
  basic shares (10:1 split Aug 2024 normalised) x adjusted close; mNAV ranges 0.63-4.15 (2023-03..2026-11).
- Thresholds tried: 1.25, 1.5, 2.0 (3 variants).
  - <= 1.25: 24.8% / 0.67 / -65.0% (IS 181.2%, OOS -1.7%)
  - <= 1.5: 43.8% / 0.80 / -65.0% (IS 154.2% / 1.91, OOS 21.6% / 0.59), ex best 10 months -46.0%
  - <= 2.0: 27.5% / 0.66 / -80.2%
  - BTC hold 16.1% / 0.53 / -57.0%; MSTR hold 31.4% / 0.72 / -80.3%, ex best 10 months -63.1%
- MSTR minus BTC next month at mNAV <= 1.5: IS on n 9 +5.18% (med +1.54), OOS on n 14 +6.00% (med +0.74) vs off +2.58% (med -4.32).
- Verdict NEAR-MISS: direction is right in both halves but 45 months, one name, stale quarterly holdings, -65% drawdown,
  and the result depends on the threshold. Unblock: weekly holdings from MSTR 8-Ks (every Monday purchase 8-K) for a daily mNAV;
  then test as a BTC-sleeve switch inside the main strategy.

## 73 BDC NAV discount
- `NetAssetValuePerShare` frame coverage is tiny before 2021 (0-16 BDCs per year-end 2009-2020; 26-39 in 2021-2024; 72-88 in 2025-26).
- Lowest quintile, 2025-03+: -0.92%/mo (med -0.06), ex best 10 -4.50; long-only -19.4% vs EW BDCs -8.2%.
- Variant lowest tercile, 2022-03+: -0.21%/mo (IS +0.01, OOS -0.28), long-only -8.5% / -0.38 vs EW BDCs -5.4%.
- 2 variants. Deep discounts kept getting deeper (credit worries 2025-26). REFUTED on what data exists; a longer
  NAV history (per-company companyfacts for ~50 BDCs) would be needed for a real IS period.

## 98 Semiconductor inventory days
- Aggregate inventory / quarterly cost of revenue x 91 for 20 large semis (82 days 2010 -> 153 at the 2023 glut -> 126 in 2026).
- Falling inventory days -> SMH next month else cash: 10.0% / 0.60 / -31.9% vs SMH hold 27.8% / 0.97 / -40.0%.
  Next-month SMH: IS on +1.99% vs off +2.50%; OOS on +1.81% vs off +4.31% (wrong way in both halves).
- Variant: first fall after a peak: 7.8% / 0.72 / -17.2% (IS on n 17 +2.66 vs off +2.17; OOS on n 5 +7.21) - too few events.
- 2 variants. REFUTED.

## Nasdaq-100 proxy check (used by 12-26 ideas 23 and 68)
Top 100 market cap among names whose current SEC listing is Nasdaq: corr 0.984 with QQQ monthly, tracking error 3.4%/yr;
cap-weighted proxy 17.4% / 1.03 / -31.5% vs QQQ 18.9% / 1.00 / -33.1%. Market caps with cap / 60-day median dollar volume
>= 3000 are dropped (ADR / multi-class share-count errors such as BNTX, VOD, BeiGene).

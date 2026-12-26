# EV/EBITDA in every stock-picking technique (2026-12-26)

Request: "lets try ev/ebitda in all our techniques". EBITDA/EV = TTM (operating income + D&A) / (market cap + debt - cash).
D&A was missing from FinancialReport, so it was fetched from SEC XBRL companyconcept (`backend/ev_ebitda_fetch.py`,
`engine/.cache/edgar/da/<TK>.json`, 1780 tickers, YTD cash-flow values de-cumulated) and matched to each report's period end
(within 10 days), point in time on the repaired report dates.

Applies only where we pick single stocks: the Sharpe-3 factor book (p4 + value overlay) and three legs of the main strategy
(shares leg = pullback10 swing, buyback day trade, bull call). Not applicable: QQQ wheel stack and overlays, RSI(2) ETFs,
BTC legs, noise band, CEF.

Raw outputs: `ev_ebitda.txt` (factor book), `ev_ebitda_mix.txt` (main strategy).

## Coverage caveat
SEC's ticker map only lists current names: 1780 of 5595 report tickers have a CIK; 37% of reports with TTM operating income
also get TTM D&A; top-1000 coverage 53% (2020) to 69% (2026) vs ~90% for FCF yield. So EBITDA/EV runs on a survivor-heavy
subset. Control: "FCF yield, D&A names" = FCF yield on exactly the names that have EBITDA/EV.

## 1. Sharpe-3 factor book (p4 + k x value L/S, 10 bp, GC .5%)
| measure (k .5)              | track IS | track OOS | OOS ex10 | alt IS | alt OOS | alt OOS ex10 |
|-----------------------------|---------:|----------:|---------:|-------:|--------:|-------------:|
| p4 alone (k 0)              | 2.94 | 2.55 | 2.12 | 3.01 | 2.37 | 1.77 |
| FCF yield (current lead)    | 3.09 | 2.67 | 2.26 | 3.14 | 2.48 | 1.91 |
| FCF yield, D&A names        | 2.98 | 2.62 | 2.21 | 3.03 | 2.46 | 1.88 |
| EBIT/EV                     | 3.04 | 2.61 | 2.20 | 3.05 | 2.47 | 1.90 |
| EBITDA/EV                   | 2.97 | 2.59 | 2.17 | 3.00 | 2.44 | 1.87 |

Monthly gain vs p4, tails (track OOS, 48 months): EBITDA/EV sum -5.3 pp, median -0.17, positive 46%, without top 5 months
-16.2; FCF yield sum +1.2, median +0.02, positive 54%, without top 5 -9.2. Rolling 12m Sharpe gain > 0: EBITDA/EV 50% of
windows, FCF yield 61%. L/S books correlate 0.90-0.95 with FCF yield / EBIT/EV / earnings yield.

Verdict: EBITDA/EV adds nothing. It is below FCF yield on the same names (2.59 vs 2.62 track OOS) and below EBIT/EV; its
monthly gains are a coin flip carried by a few months. The survivor subset alone costs FCF yield ~0.05 Sharpe, the rest is
the measure. Keep p4 + 0.5 FCF yield.

## 2. Main strategy (weights fixed, mix_sweep IS Sharpe >= 3.1 row)
Per trade by EBITDA/EV at entry (terciles cut on IS 2020-23 trades with positive EBITDA), IS | OOS 2024+:
- shares leg: no order. IS mean expensive 8.0% vs mid 14.9% vs cheap 10.5%, but OOS expensive 12.2% (n 21) beats cheap
  12.8% without its 5 best (-5.0%, n 6). Median flips too.
- buyback day trade: IS clean order (mean cheap -0.47%, mid -0.66%, expensive -1.67%; median 0.00 / -0.98 / -2.12). OOS the
  order holds on the mean only (0.35 / 0.50 / 0.05%); medians 0.12 / 0.36 / 0.25 and without the 5 best -0.77 / -0.16 /
  -0.43 do not confirm. 60% of trades have no data (no D&A or no report): that bucket is the best one OOS (+0.70%).
- bull call: IS expensive worst (14.9% vs 37.0% cheap, p10 -72%), OOS reversed (expensive 31.9%, n 10; cheap n 5).

Mix (full CAGR / Sharpe / DD | OOS CAGR / Sharpe | ex best 10 days):
| filter                                         | full              | OOS          | ex10  |
|------------------------------------------------|-------------------|--------------|-------|
| baseline (all trades)                          | 67.3 / 2.97 / -12.5 | 55.3 / 2.80 | 55.0 |
| shares: drop EBITDA <= 0                       | 66.1 / 2.92 / -12.3 | 54.6 / 2.77 | 53.8 |
| shares: drop EBITDA <= 0 + expensive           | 66.2 / 2.93 / -12.0 | 53.3 / 2.72 |       |
| shares: cheap only                             | 64.5 / 2.87 / -12.0 | 53.2 / 2.70 |       |
| buyback: drop EBITDA <= 0                      | 67.6 / 2.98 / -12.5 | 56.0 / 2.83 | 55.3 |
| buyback: drop EBITDA <= 0 + expensive          | 69.2 / 3.05 / -12.3 | 56.1 / 2.87 | 56.7 |
| buyback: cheap only                            | 64.0 / 2.88 / -12.2 | 50.9 / 2.66 | 51.3 |
| bull call: drop EBITDA <= 0 + expensive        | 66.2 / 2.98 / -12.0 | 54.5 / 2.80 | 54.2 |
| all three: drop EBITDA <= 0 + expensive        | 66.9 / 3.02 / -11.8 | 53.3 / 2.79 | 54.6 |
| all three: cheap only                          | 58.7 / 2.79 / -11.6 | 47.8 / 2.57 | 47.0 |

Verdict: no change to the shares leg or bull call (filters cut good trades; OOS worse). The only positive row is the buyback
day trade without the expensive tercile (+0.07 OOS Sharpe, +0.8 pp CAGR, ex best 10 days also up), but per trade the OOS
edge lives in the mean only, not the median or the trimmed mean, and the filter only touches the 40% of trades that have
data. Weak lead, not adopted: recheck when more OOS buyback trades exist, and with delisted names' D&A (needs CIKs from
EDGAR full-text / company index, not the current ticker map).

## Shortcuts
- D&A only for names in SEC's current ticker map (survivors); delisted names are "no data".
- Market cap in the main-strategy check = previous raw close x last reported shares; a split between report and entry
  misprices it until the next report.
- Factor book: section 1 (cost grid) not rerun for EBITDA/EV.

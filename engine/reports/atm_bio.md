# ATM-offering 8-K short, biotech/pharma vs non-biotech (2026-12-24): biotech refuted, non-bio small a post-hoc lead

Script: `engine/experiments/atm_bio.py` (rules of `atm_short.py` / `merger_arb.py`: EDGAR full-text 8-Ks with
"at-the-market offering", one event per ticker per 90 days, short the next open, activist_13d filters: price >= $3,
20d median dollar volume >= $1M; "small" = dollar volume <= $10M). Cost: 25 bp a side (50 bp round trip,
insider_cluster's COST, used by activist_13d's 10-slot book) plus 20%/yr borrow on full exposure. Sector = Polygon SIC code as of the filing month: 2833-2836 or 8731
= biotech/pharma. Stack = "A+3D take 4x, wait" plus 0.2x / 0.4x of the short's excess over bills.
Output: `atm_bio.txt`. Cells are CAGR / Sharpe / MaxDD, all 2020-03..2026-12 | IS 2020-23 | OOS 2024+.

2,097 events: 513 biotech/pharma (300 small), 1,477 non-bio (580 small), 107 with no SIC (dropped).

| book | alone all | IS | OOS | Sharpe w/o best 10 days | stack + 0.2x (all / IS / OOS) |
|---|---|---|---|---|---|
| stack alone | 44.9% / 2.36 / -11% | 2.53 | 2.17 | | |
| biotech all/21 | -19.3% / -0.55 / -85% | -0.62 | -0.47 | -0.91 | 2.08 / 2.24 / 1.89 |
| biotech small/21 | -13.8% / -0.49 / -75% | -0.62 | -0.38 | -0.87 | 2.16 / 2.33 / 1.96 |
| biotech small/5 | -16.4% / -1.57 / -74% | -1.72 | -1.39 | -2.22 | 2.12 / 2.28 / 1.94 |
| non-bio all/21 | -1.2% / 0.14 / -74% | -0.11 | 0.49 | -0.23 | 2.39 / 2.42 / 2.34 |
| non-bio small/21 | +7.2% / 0.39 / -56% | 0.33 | 0.45 | -0.11 | 2.44 / 2.58 / 2.27 |
| non-bio small/63 | +5.0% / 0.32 / -65% | 0.18 | 0.48 | -0.07 | 2.47 / 2.60 / 2.33 |

Biotech: every one of the 6 cells loses in both halves (Sharpe -0.49 to -1.57) and every stack mix lowers the stack.
Biotech names that sell stock through an ATM still have binary catalysts ahead, so their squeezes cost the short more
than the dilution drift pays.

Non-bio: the whole edge of the original ATM short sits here. small/21 and small/63 add +0.08 to +0.11 Sharpe at 0.2x,
in both halves. But without its 10 best days each stream's Sharpe drops below 0 (-0.11, -0.07): the add comes from a
few crash days of the shorted names. Alone they draw down -56% to -65%. Borrow on these names is often much more than
20%/yr, or not available.

Verdict: the ATM short is not a biotech trade. Shorting biotech ATMs is refuted. Non-bio small/21 or small/63 at 0.2x
is the original post-hoc lead (stack 2.36 to 2.44-2.47), here no stronger and still tail-dependent. Not adopted.
Do not run it without real borrow rates (e.g. IBKR borrow fee history).

Caveat: prices come from the activist_13d panel, which has no bad-print mask (smallcap_signals.md found 371 fake >100% days among small caps); the dollar-volume floor and $3 price filter remove most of them.

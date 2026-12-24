# 3 down days hold 5 on IWM, split by the size of the 3-day drop (2026-12-24): a 2-3% minimum drop helps, after the fact

Script: `engine/experiments/iwm_3down_depth.py`, raw output `iwm_3down_depth.txt`. IWM 2000-05..2026-12, buy at the close
after three down closes, hold 5 sessions, 2 bp a side. Stack = "A+3D take 4x, wait" over bills, IS 2020-23 / OOS 2024+.

| rule (close > SMA200) | trades | Sharpe 2000-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 183 | 0.43 | 0.97 | 0.41 | 2.19 -> 2.22 / 2.42 -> 2.39 / 1.91 -> 2.03 |
| drop >= 1.5% | 149 | 0.25 | 1.14 | 0.32 | 2.28 / 2.49 / 2.04 |
| drop >= 2% | 138 | 0.31 | 1.31 | 0.42 | 2.36 / 2.59 / 2.09 |
| drop >= 3% | 85 | 0.45 | 1.46 | 0.54 | 2.36 / 2.70 / 1.96 |
| drop >= 4% | 38 | 0.06 | 1.14 | 0.07 | 2.23 / 2.59 / 1.80 |
| drop >= 5% | 16 | 0.21 | 1.01 | 0.09 | 2.19 / 2.59 / 1.69 |

Median 5-day trade by drop bucket (SMA200 filter): drops under 1.5% lose since 2020 (2020-23 median -1.35%, 6 trades;
2024+ -0.11%, 5 trades); 3-5% drops are positive in every period (+0.85% / +1.38% / +1.04%). Over 5% is mixed (2000-19
median -0.43%, 11 trades).

Without the SMA200 filter every variant lowers the stack (1.58-1.75): the big drops in bear markets keep falling
(2020-23 >5% bucket median -0.92%, 25 trades). The filter is required.

Verdict: lead, not adopted. A minimum 3-day drop of 2-3% lifts the stack from 2.22 (any drop) to 2.36 and the tails
are a bit better (0.42-0.54 without the best 10 days), but the threshold was chosen after seeing the table, and before
2020 the stream is weak (Sharpe 0.31-0.45). Paper-trade "drop >= 2%" beside the stack before any money.
Note: the base rule here adds +0.03 to the stack, against +0.16 in smallcap_signals.md (different hold loop and window);
not reconciled.

## Knife-edge check around "drop >= 3%" (stack all / IS / OOS; stream Sharpe 2000-19; without best 10 days)

| min drop | hold 3 | hold 5 | hold 7 |
|---|---|---|---|
| 2.5% | 2.12 / 2.43 / 1.77; 0.35; 0.25 | 2.27 / 2.57 / 1.90; 0.36; 0.39 | 2.29 / 2.55 / 1.99; 0.39; 0.43 |
| 3% | 2.18 / 2.46 / 1.84; 0.40; 0.33 | 2.36 / 2.70 / 1.96; 0.45; 0.54 | 2.43 / 2.76 / 2.05; 0.41; 0.54 |
| 3.5% | 2.13 / 2.46 / 1.73; 0.01; -0.07 | 2.31 / 2.72 / 1.81; 0.03; 0.17 | 2.42 / 2.85 / 1.89; 0.08; 0.27 |

3% is a local peak: 2.5% has weaker tails and 3.5% has no edge before 2020 (Sharpe 0.01-0.08). Longer holds help at
every threshold; hold 3 lowers the stack OOS. Best cell "drop >= 3%, hold 7": 2.43 / 2.76 / 2.05, also picked after the
fact. Still a lead: paper-trade "drop >= 3%, hold 5-7" beside the stack.

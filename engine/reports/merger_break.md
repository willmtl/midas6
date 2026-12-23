# Merger break recovery (List 9 #7)

Script: `engine/experiments/list9/merger_break.py`. Output: `merger_break.txt`, `merger_break_rows.csv`.

**Idea:** after a deal breaks, the target overshoots below its pre-deal price and then recovers. Buy shares or call spreads.

**Method:**
- Termination 8-Ks come from EDGAR full-text search (4 phrases, 2016-10..2026-11, one event per ticker per 60 days): 4,279 filings.
- Each is kept only if the same filer has a "definitive agreement to be acquired" 8-K in the prior 730 days. That leaves 109 breaks across 76 tickers with px >= 3.
- Entry is the open after the filing. Returns are measured over 5/21/63 sessions, minus SPY.
- Control: the same tickers' -8% days at least 250 sessions from any deal or termination filing (n 1,549).

## Result: refuted, targets keep drifting down

| set | h | n | median | win | IS median | OOS median |
|---|---|---|---|---|---|---|
| all breaks | 21d | 80 | -0.67% | 41% | -0.27% | -0.67% |
| all breaks | 63d | 60 | -5.50% | 32% | -1.11% | -6.76% |
| below pre-deal | 21d | 46 | -0.38% | 48% | +1.16% | -0.74% |
| below pre-deal | 63d | 37 | -4.39% | 35% | -0.13% | -11.69% |
| below pre-deal, break day <= -8% | 63d | 6 | -10.06% | 33% | +10.07% (n2) | -17.24% (n4) |
| control -8% days | 63d | 1549 | -3.43% | 45% | | |

- No recovery in any cut. Medians are negative at 63d, and OOS is worse than IS. The 63d mean is -11% because the left tail runs deep (p10 -41%). Busted targets are mostly small caps whose standalone story failed.
- Only the IS "below pre-deal" 21d cell is positive (+1.16%, n19), and the same cell is negative OOS. Not robust.
- The bigger-break subset (n6) is too small and splits by sign IS/OOS.
- Compared with `merger_arb_cash.md`: that study is the spread *during* live deals. This one is the leg after a break, and no edge appears there.

Options not priced: the share effect fails both gates. The data even leans to the short side, but a 63d median of -5.5% vs the control's -3.4% is not a clear excess.

**Caveat:** the event set is 8-K text matching. Some "terminate the merger agreement" hits are acquirers or unrelated mergers, but the prior "to be acquired" 8-K requirement filters most of those out. Small IS n (22) because full-text 8-K coverage is thinner before 2020.

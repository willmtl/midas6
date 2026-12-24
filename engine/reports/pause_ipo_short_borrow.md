# Down volatility pause and IPO day 150 shorts with real IBKR borrow: both refuted (2026-12-24)

Script `engine/experiments/pause_ipo_short_borrow.py`, output `pause_ipo_short_borrow.txt`, rows `pause_ipo_short_borrow_rows.csv`.
Follow-up to `halt_resume.md` (down pauses keep falling) and `ipo_lockup_shares.md` (day 150 down in every size group). Both were "needs borrow cost".

## Test
- Borrow: `engine.data.borrow()` (IBorrowDesk export of IBKR's stock-loan file). At entry, the last row dated before the entry day, within 7 days. Shortable = available > 0. Fee charged per calendar day held, /360. Before 2021-02 the rows are 09:30 snapshots.
- Every row in the file had available > 0, so "not shortable" means "no IB row". That mixes names IB would not lend with ticker mismatches: the export keys on IB's latest symbol, and older symbols aren't recorded.
- Pause: 293 down LULD/volatility pauses, reopen 5-50% below the pre-halt price, pre-halt price >= $3 (`halt_resume_rows.parquet`). Short at the reopen. Cover at the 15:55 close (no borrow) or at the next close (one night of borrow). 20 and 50 bp a side.
- IPO: `ipo_lockup_shares.py` universe. Short at the close before listing + 150 days, cover 5 sessions later. Day 120 and day 180 for comparison. Split-adjusted. 20 bp a side.
- IS <= 2023, OOS 2024+. Short P&L in % of the entry price; + = the stock fell.

## Pause: the effect is in the names IB can't lend
| | n | median IS / OOS | win | p5 | worst |
|---|---|---|---|---|---|
| IB row before entry | 54% of events, fee median 17% | | | | |
| shortable, to 15:55, 20 bp | 86 / 72 | +0.13 / -0.20 | 50% | -31 | -82 |
| shortable, to next close, 20 bp + borrow | 84 / 70 | -6.69 / +1.40 | 47% | -78 | -221 |
| shortable, to next close, 50 bp | 84 / 70 | -7.29 / +0.80 | 45% | -79 | -222 |
| no IB row, to next close | 81 / 51 | +9.58 / +14.02 | 69% | -32 | -380 |

- The whole "down pauses keep falling" edge sits in names with no IB borrow (median +12%). On names you can actually short, it's gone: about 0 same day, and next close negative in-sample, with a -221% worst case.
- Verdict: refuted as a tradeable short. It looks like the hard-to-borrow premium: the drift is real only where shorting is blocked.

## IPO day 150: small, gone out of sample once borrow is paid
| | n IS / OOS | median IS / OOS | win | ex-top-5% mean | p5 |
|---|---|---|---|---|---|
| gross, all | 588 / 272 | +2.46 / +0.89 | 60% | -0.07 | -18.8 |
| net 20 bp + borrow, shortable | 513 / 258 | +1.40 / -0.03 | 56% | -1.00 | -20.2 |
| day 120, net shortable | 521 / 260 | +0.04 / -0.54 | 49% | -2.08 | -23.0 |
| day 180, net shortable | 508 / 254 | -1.57 / -2.02 | 43% | -3.58 | -24.3 |
| paired day 150 - day 120, same name | 507 / 249 | +1.54 / +0.65 | 55% | -1.40 | -27.4 |

- IB had a row for 90% of these IPOs at day 120-180. Entry fee median 2.5%; 28% of names were above 10% and 10% above 50%.
- After borrow and costs, OOS median is about 0, and the ex-top-5% mean is negative in both halves. Losses go to -192%.
- Verdict: refuted. The day 150 dip is about 1-2 pt in-sample, smaller than the borrow fee and the tail on these names.

## Caveats
- The pause "no IB row" group includes ticker mismatches (for example GALTU, SGMO, PHUN), so it's not a clean "unborrowable" group.
- Fills at the pause reopen are optimistic (no locate, no slippage beyond 20/50 bp).

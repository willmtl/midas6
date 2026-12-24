# Put spreads on three bearish leads (Reg SHO threshold, down volatility pause, IPO day 150): refuted (2026-12-24)

Script: `engine/experiments/put_spread_leads.py`. Output: `put_spread_leads.txt`, rows `put_spread_leads_rows.csv`.
Follow-ups to `regsho_threshold_breakout.md`, `halt_resume.md` and `ipo_lockup_shares.md`.

## Setup
- Spread: long put nearest spot, bought at the ask; short put nearest 0.90 × spot, sold at the bid; 15:50 ThetaData 5m NBBO.
- Exit: long at the bid, short at the ask.
- First expiration on or after entry + 30 days (Reg SHO), + 7 (pause), + 14 (IPO).
- Control: the same name 21 sessions earlier.
- `stk` = short stock over the same dates, with no borrow cost.

## Results (median P&L, % of debit)
| lead | n | debit / width (% of spot) | spread both legs | opt median IS / OOS | short stock median IS / OOS |
|---|---|---|---|---|---|
| Reg SHO, event | 48 | 9.2 / 10.4 | 6.4% | -80.5 / -83.2 (OOS 0% win) | +3.0 / +16.4 |
| Volatility pause, event | 14 | 10.6 / 11.1 | 5.7% | -58.9 all (OOS n 2) | n too small |
| IPO day 150, event | 223 | 6.8 / 11.5 | 3.4% | -60.0 / -84.5 | +4.3 / +0.4 |
| IPO day 150, control | 223 | 6.5 / 11.8 | 2.8% | -63.6 / -70.2 | +1.2 / +1.4 |

- The stock-side effect is still there, especially on Reg SHO names: short stock median +12.1% (OOS +16.4%, 77% win). But the puts on these names are so wide and so expensive that the debit is often as large as or larger than the spread width; in several rows it is above the width. A put spread cannot pay.
- Paired event minus control (same name): Reg SHO -6.3, pause -6.8, IPO +7.1 (IS +10.4, OOS -7.8). Nothing holds in both halves.

## Verdict
Refuted as option trades: the cost of options on these names eats the move. The only way to use the Reg SHO effect is a short stock or stock-borrow trade, which needs borrow cost and availability (blocked; see `borrow_put_screen.md`). The IPO lead still needs real lockup dates from 424B4 filings.

## Caveats
- Many events have no listed options or no 10% OTM strike (see the skipped counts in the .txt).
- Short stock ignores borrow fees and locate failures, which are large on threshold-list names.
- The deck-stack exec link dropped during the run. The run still finished and wrote its output.

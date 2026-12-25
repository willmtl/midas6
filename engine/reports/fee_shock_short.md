# High IBKR borrow fee as a short signal, all US names (2026-12-25)

Follow-up of `regsho_lead_deep.md`. There, Reg SHO joiners >= $10 with an entry fee >= 100% made a median +11% (hedged, n 63), but the threshold was picked after the fact. Question: is the fee by itself the signal?

## Setup
- Events: every US name in the IBorrowDesk export whose daily max fee first reaches F (50 / 100 / 200%) after 30 calendar days below F:
  - shares available > 0 that day;
  - price >= $5 or $10, 20-day dollar volume >= $1M.
  - That gives 4693 events, 2017-2026.
- Entry at the next session open after the fee day. Short h sessions; real fee accrued /360; 20 bp a side; split-adjusted.
- Hedged = plus long IWM. IS <= 2023, OOS 2024+.
- Script `engine/experiments/fee_shock_short.py`; output `fee_shock_short.txt`, `_rows.csv`.

## Results (20 sessions, hedged with IWM, price >= $10, medians)
| Fee reaches | All names | On the Reg SHO list | Not on the list |
|---|---|---|---|
| 50% | -2.7 (n 2041; IS -2.4, OOS -3.4) | +5.4 (n 48; IS +7.4, OOS +3.5; ex-top5% -0.3) | -3.1 (n 1717) |
| 100% | -5.7 (n 890; IS -5.2, OOS -6.4) | **+6.9 (n 43; IS +2.9, OOS +12.2; ex-top5% +9.0; worst -28)** | -6.4 (n 752) |
| 200% | -2.9 (n 300) | +12.5 (n 35; IS +11.8, OOS +13.3; worst -50) | -6.4 (n 237) |

- **The fee alone is not a signal; it is a cost.** A high fee on its own loses money as a short:
  - this holds at every threshold, every holding period (5-40 sessions), plain or hedged, IS and OOS;
  - win rate is 31-45%;
  - the stock does not fall enough to pay the fee.
- **High fee plus being on the Reg SHO threshold list is positive in both halves**, at 100% and at 200%. This event definition (fee crossing) is independent of the one in `regsho_lead_deep` (list join), and both agree. The events overlap, so this is not a separate sample.
- The 40-session worst trade (-4145%) is one squeeze or unadjusted split; that tail is why 40 sessions is ruled out.

## Verdict
- The fee as a short signal on its own: refuted.
- The Reg SHO lead narrows to the interaction: a name on the Nasdaq threshold list (persistent fails to deliver) whose IBKR fee is >= 100%, shorted 20 sessions with an IWM hedge.
  - Fee crossing: n 43, median +6.9%, 70% win, IS +2.9 / OOS +12.2, worst -28%.
  - List join: n 63, median +11%.
- Still small (about 20 IS trades) and post-hoc on the threshold. It stays a paper-trade lead, sized 2-3% per name.

## Caveats
- Reg SHO list data starts 2019-09, so the "on the list" split covers 2019-09+ only.
- Recalls and locate failures are not modelled.
- The IBorrowDesk daily max fee can come from a late-day snapshot; entry at the next open avoids look-ahead.

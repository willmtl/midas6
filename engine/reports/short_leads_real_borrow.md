# Short-side leads re-priced with real IBKR borrow

Script: `engine/experiments/short_leads_real_borrow.py`. Output: `short_leads_real_borrow.txt`. Per-event rows: `short_leads_real_borrow_rows.csv`.

Three leads were costed with a flat borrow fee. This study re-prices them with IBorrowDesk/IBKR history from `engine.data.borrow()`:

- **De-SPAC / reverse-merger shorts**
  - Events: 8-K Item 5.06 shell exits, first filing per company.
  - Filter: entry at $5 or more.
  - Hold: 126 sessions.
- **Auditor resignation shorts**
  - Events: 8-K Item 4.01 resignations.
  - Filter: $5 or more; no SPAC or name-change deal.
  - Hold: 126 sessions.
- **ATM-offering 8-K short overlay**
  - Events: the efts "at-the-market offering" 8-Ks.
  - Filter: prior close of $3 or more; 20-day median dollar volume of $1-10M.
  - Hold: 21 sessions.

Rules shared by all three leads:

- **Entry and exit:** short at the next open, cover at the close.
- **Delisted names:** covered at the last close.
- **Trading cost:** 25 bp a side.
- **Shortable:** the last IB row in the 7 days before entry exists and has available > 0.
- **Borrow cost:** each held day's fee, carried forward, ÷360 on the marked position.
- **Old assumption ("flat"):** 20%/yr.
- **Excess (`_x`):** short return minus a short SPY over the same days.
- **Periods:** IS ≤ 2023, OOS 2024+.
- **Units:** all figures are % of entry notional.

Ticker caveat: the borrow file uses IB's *latest* symbol. A miss can mean IB never carried the name (not shortable) or that the name was renamed. Columns for multiple conids are merged by taking the max.

## Results (shortable events only)

### Coverage and borrow fees

| lead | events | IB row at entry | shortable (IS / OOS) | entry fee: median / p90 | fee doubled (+10 pts) while held |
|---|---|---|---|---|---|
| De-SPAC / reverse merger | 363 | 53% | 54% (51% / 67%) | 8.5% / 71% | 52% |
| Auditor resignation | 328 | 86% | 86% (81% / 96%) | 1.0% / 13% | 12% |
| ATM 8-K | 954 | 86% | 86% (83% / 90%) | 0.8% / 26% | 3% |

### Excess return over short SPY: flat 20% fee vs real fee

| lead | flat 20%: median / win / ex-top-5% mean / p5 | real fee: median / win / ex-top-5% mean / p5 / worst |
|---|---|---|
| De-SPAC / reverse merger | +32.0 / 76% / +20.1 / −61 | +24.9 / 71% / +7.3 / −124 / −273 |
| Auditor resignation | −1.6 / 46% / −9.4 / −73 | +6.7 / 60% / −1.4 / −63 / −284 |
| ATM 8-K | +1.9 / 56% / −0.2 / −35 | +3.0 / 62% / +0.7 / −34 / −93 |

### Real fee by period

| lead | IS: excess median / ex-top-5% mean | OOS: excess median / ex-top-5% mean | raw short return after borrow (not SPY-adjusted), OOS median |
|---|---|---|---|
| De-SPAC / reverse merger | +24.1 / +8.2 | +31.9 / +5.8 | +18.3 |
| Auditor resignation | +7.3 / +1.4 | +3.3 / −5.2 | −7.5 |
| ATM 8-K | +3.0 / +1.0 | +3.0 / +0.2 | +2.9 |

## Read

**De-SPAC / reverse-merger shorts.** Real borrow hurts this lead badly. Only 54% of events were shortable at IB.

- **What the fees did:** the shortable names carried an 8.5% median fee. In 52% of them the fee at least doubled while the position was held, with spikes up to 590%/yr (EVEX 2022).
- **Effect on returns:**
  - Median excess fell from +32 to +25.
  - The ex-top-5% mean fell from +20 to +7.
  - p5 doubled to −124%.
- **Where the edge sits:** the best gross returns are in names IB could not lend (median +51%).
- **Verdict:** the median edge survives, but the tail is too fat for a real book. Keep the lead only with a fee cap and a stop. Do not adopt as-is.

**Auditor resignation shorts.**

- **Borrow is cheap:** median fee 1%, so real borrow beats the flat 20% assumption.
- **No standalone short edge:** the raw short after borrow has a median of −3.0 (all) and −7.5 (OOS), with win rates of 44% and 40%.
- **What does survive:** only the long-SPY hedged spread is positive (median +6.7). Its ex-top-5% mean is −1.4, and OOS weakens to +3.3 / −5.2.
- **Verdict:** dead as a short. It would need a market hedge, and even then it fades out of sample.

**ATM-offering 8-K short overlay.**

- **Borrow:** cheap and stable (median fee 0.8%, 3% of fees spiked, 86% shortable). Real borrow is slightly better than the flat 20% assumption.
- **Returns:** stable and small. Median +3.0 excess in both IS and OOS, win 62%, ex-top-5% mean +0.7, p5 −34.
- **Fee filter:**
  - Most of the median edge sits in the 10-50% fee bucket (n 72: median +13.1, win 78%). Expensive borrow marks the names the crowd already shorts.
  - n is small and the bucket was not chosen beforehand, so it is a lead only.
- **Verdict:** confirmed. The 20% flat assumption was conservative. The overlay's economics stand.

Caveats:

- `available` never hit 0 while held for any event. The export seems to drop rows rather than report 0, so a recall risk is not visible in this data.
- For shell and auditor events, prices are adjusted `data.bars`. The ATM lead uses unadjusted grouped bars and skips windows that cross a split.

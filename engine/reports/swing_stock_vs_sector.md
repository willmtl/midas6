# Stock spread when the company drives the 4% day, sector ETF spread when the sector does: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 20`. Output: `swing_options_l12.txt`.
List 12 idea 20.

## Setup
- Trades: the 102 pullback10 4% day swings. The 4% day is the session before the k0 entry for the same setup; pullback10 itself enters later.
- Sector share: the best-fit ETF's return on the 4% day divided by the stock's 4% day return (ETF list as in `swing_consolidate_etf.md`). This splits the trades into 30 stock-specific (share < 0.5) and 72 sector-shared.
- Stock: ATM / +20% call spread (25-45 days out). ETF: ATM / +5% call spread (20-50 days out). Both use ask/bid at EOD and are held over the swing dates.

## Results (options per $ of premium, shares per $ of position; median)
| | stock shares IS / OOS | stock spread IS / OOS | ETF shares IS / OOS | ETF spread IS / OOS |
|---|---|---|---|---|
| stock-specific (n 24 / 6) | 10.54 / 2.58 | 55.00 / 2.67 | 3.36 / 2.86 | -22.84 / -15.40 |
| sector-shared (n 53 / 19) | — | 20.23 / 131.25 | 8.09 / 11.44 | -62.73 / 51.03 |

## Verdict
Refuted. On sector-shared moves the ETF spread loses IS (median -63) and wins OOS (+51), but even OOS the stock spread is better (+131). On stock-specific moves the stock spread is better IS and roughly flat OOS (n 6). The stock beats the sector in every cell, so routing to sector options adds nothing.

## Caveats
- ETF option fills at the 16:15 close are very wide (see `swing_consolidate_etf.md`), which handicaps the ETF spread. OOS stock-specific n 6.

# SPY around buffer-ETF reset dates — partly blocked

**Idea:** Defined-outcome/buffer ETFs reset their option packages on fixed dates and might move SPY near those dates.

**Tried:** `engine/experiments/buffer_etf_reset.py`, output in `buffer_etf_reset.txt`. Calendar-only test on SPY daily, 2007-2026, bp excess over the 250d mean.
- Innovator and FT Vest monthly series reset on the first session of the month. The largest series, and JPM Hedged Equity (JHEQX), reset at quarter turns.
- Month turns carry their own known effect, so quarter turns are compared with the other month turns.

**Result:**
- Reset day (+1) at quarter turns (n76): +20.6 bp, t 1.48; IS mean +41.7, OOS −3.4.
- Other month turns: +2.1.
- Window −1..+1 at quarter turns: +19.4, t 0.93; OOS median −29.7.
- Days −2/−1 before quarter turns are slightly negative (−16.5, t −1.35).
- Nothing holds OOS. No options were priced.

**Blocked:** The real test needs per-series reset notional, AUM and option-package size by date, so flow-heavy resets can be separated from light ones.
- innovatoretfs.com shows current AUM only.
- **Would unblock:** daily shares outstanding per buffer ETF (ETF issuer daily holdings files, or a paid feed such as ETF Global or Bloomberg), plus N-PORT option positions from EDGAR for the package strikes.

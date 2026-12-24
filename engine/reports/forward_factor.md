# Forward factor calendar (video 6ao3uXE5KhU)

Claim: 30/60 ATM call calendar entered when FF = (IV_front - IV_fwd) / IV_fwd is high (> ~0.2), no earnings before the
back expiry: 27% CAGR, Sharpe 2.4. Script `engine/experiments/forward_factor.py`, full output `forward_factor.txt`.

Setup: cached 15:50 chains 2020-2026, 12 names (SPY QQQ IWM AAPL AMZN AVGO COST GOOGL META MSFT NVDA TSLA; NFLX dropped,
chains cached only to 2022; TSLA ends 2025). Entry every 5th session per ticker, front 25-35 DTE, back 53-60 DTE (cache
stops at 60), strike nearest the parity forward, close as a spread on the front expiry. Fills halfway mid-to-far side,
no fees. Return on debit per cycle.

## Result: refuted

No earnings to back expiry, all years, by FF quintile (mean / median per cycle):

| FF bin | n | mean | median | win |
|---|---|---|---|---|
| q1 (lowest) | 136 | -9.1% | -7.0% | 46% |
| q2 | 135 | -11.2% | -13.7% | 40% |
| q3 | 135 | -8.9% | -19.8% | 41% |
| q4 | 135 | -16.0% | -22.2% | 36% |
| q5 (highest) | 136 | -12.8% | -25.2% | 37% |
| FF > 0.2 | 36 | -24.1% | -58.7% | 25% |

- High FF is the worst bin, not the best, in 2020-22 (FF>0.2 median -75%) and 2023+ (-57%). Without earnings filter same order.
- No tail rescue: means without the top 1% are lower everywhere.
- Costs dominate: SPY at mid is +7.8% mean / +7.3% median per cycle, at half fill -3.6% / -10.4% (FF > 0.1 does not help at either).
  Same story as `dcal_liquid.md`: calendar edge at mid, gone at tradable fills.

## Verdict

No forward-factor edge in our names. Not adopted. Not tested: 30/90 pair and 60/90 (cache stops at 60 DTE), 35-delta
double calendar, ex-earnings IV, Kelly sizing.

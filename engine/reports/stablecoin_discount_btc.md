# Stablecoin discount as a BTC hedge trigger (List 12 #93, 2026-12-24)

Script `engine/experiments/list12_btc/stable_discount.py` (data from `fetch_free.py`: Coin Metrics community PriceUSD for
USDT and USDC, yfinance BTC-USD). Run from a working folder holding `cm_usdt_px.parquet`, `cm_usdc_px.parquet`, `yf.parquet`.

**Idea**: when a stablecoin trades at a discount (a dislocation), hedge BTC with an IBIT put spread or cut BTC instead.
Score one event per dislocation.

**Method**: a dislocation day is a daily close below 0.995 or 0.99. An episode starts on the first such day, with at least
30 days since the previous one. The outcome is measured from the next BTC close: r5, r20 and worst20 (the worst close-to-entry
drawdown within 20 days). The baseline is every day since 2017.

**Result**:
| trigger | episodes | r20 median | worst20 median | share worst20 < -10% |
|---|---|---|---|---|
| USDT < 0.995 | 10 (2017-2020) | +0.14 | -0.033 | 20% |
| USDT < 0.99 | 8 | +0.027 | -0.038 | 38% |
| USDC < 0.995 | 2 (2020-03-12, 2023-03-11) | +0.25 | -0.049 | 0% |
| all days 2017+ | - | +0.012 | -0.051 (p10 -0.209) | 0.30 |

- There have been no discount days since 2023-03-11 (USDC at 0.971, the SVB weekend). After that date BTC returned +28% over
  20 days. IBIT options began trading in 2024-11, so there are zero events in the IBIT era.
- The paths after a discount were no worse than ordinary days. The median worst20 is shallower than the baseline. The one bad
  episode was 2018-01-27 (worst20 -41%), which fell inside the 2018 bear market anyway.

**Verdict**: *Blocked* for the IBIT put spread leg, because there are no events while IBIT options exist. On BTC itself the
trigger is **not supported**: a discount did not come before worse drawdowns, and the biggest one (USDC 2023) came before a rally.
- Unblock: a new USDT or USDC dislocation below 0.99 while IBIT options trade. The test would then need about 5 or more such
  events to say anything.
- Not tested: venue-confirmed discounts (Curve pool, Kraken USDT/USD). Daily Coin Metrics prices already show every major depeg.

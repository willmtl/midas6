# Adopted BTC sleeves expressed with IBIT call spreads vs IBIT shares vs bills (List 12 #91, 2026-12-24)

Script `engine/experiments/list12_btc/ibit_spreads.py` (signals in `signals.py`, option helpers in `opts.py`). Data: IBIT 15:50
chains 2024-11-19 -> 2026-12-22 (ThetaData, `engine/.cache/chain_1550/IBIT/days`), yfinance IBIT closes, Coin Metrics NUPL,
Bybit OI.

**Setup**: holding spells of the main sleeve (BTC 20d trend AND NUPL > 180d SMA AND +DI > -DI, only while QQQ > 200d; the
Binance long/short filter and the x1.5 boost are left out) and of the OI-reset sleeve (hold 20 days). Entry on the first IBIT
session on or after the spell starts, exit on the first session on or after it ends. Three ways to hold one unit of sleeve capital:
- shares: IBIT close to close;
- spread sleeve: 10% of capital in a ~45 DTE 100%/110% call spread (buy at ask, sell at bid, roll at 7 days left), 90% in bills;
- bills: 4.5%/yr (fixed, not the actual T-bill path).
Options only exist from 2024-11, so the whole test is out of sample for both sleeves (adopted on 2014-2023 data plus 2024+).

**Result** (sum of episode returns, worst / best episode, win rate). Exit value is floored at the spread's intrinsic value
(exercise the long rather than sell a deep in-the-money spread at a wide bid); without that floor the spread sleeve looked
much worse (OI reset +27%), because the 15:50 bid of a deep in-the-money spread is often far below intrinsic.

| sleeve | episodes | shares | spread sleeve | bills |
|---|---|---|---|---|
| OI reset | 14 | +47.6% (worst -19.9%, best +21.2%, win 64%) | +57.2% (worst -9.7%, best +18.5%, win 64%) | +3.5% |
| OI reset, without best | 13 | +26.4% | +38.7% | |
| main | 16 | -23.7% (worst -5.4%, best +6.2%, win 25%) | -22.2% (worst -6.6%, best +8.8%, win 19%) | +2.2% |

- Spread sleeve / shares, OI reset: up episodes capture 1.02 of the share move, down episodes lose 0.81. Main sleeve: 1.62 up,
  1.16 down (short spells of 1-7 days pay the bid/ask on entry and exit).
- The spread sleeve halves the single worst OI-reset episode (2026-05-14: shares -19.9%, spreads -9.7%); the loss is capped at
  the 10% premium per roll.
- The edge does not hang on one episode: without the best episode the spread sleeve still leads (+38.7% vs +26.4%).
- In the IBIT era the main sleeve lost money in any form (4 of 16 spells up, many 1-7 day whipsaws in 2025-2026); bills win.

**Verdict**: **partly confirmed**, later **refuted** by the follow-up [btc_oi_reset_sleeve_deep.md](btc_oi_reset_sleeve_deep.md): the edge needs exits at intrinsic, and at mid the sleeve trails shares. For the OI-reset sleeve (20-day holds), a 10%-premium 100/110 call spread sleeve beat IBIT
shares: higher sum (+57% vs +48%), half the worst episode (-9.7% vs -19.9%), same win rate. Worth paper-trading fills on the
deep in-the-money exits before adopting. For the main sleeve, spreads don't help: it lost money in every form over 2024-11 to
2026-10, and its short spells pay the option bid/ask twice. Caveat: 14 and 16 episodes, one regime (2025-2026), whole test out
of sample.

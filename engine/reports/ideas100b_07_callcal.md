# New idea 7: long call calendar as the bull leg (2026-12-26)

**Verdict: REFUTED.** The call calendar loses money where the bull call makes it and gives up most of the gap-up weeks.
- Gated (QQQ above its 50-day mean), 5% of equity debit per position: bull call 0.50/0.25 ~30 DTE 5.40% CAGR / 0.39
  Sharpe / -34.5% DD (IS 0.76, OOS -0.00); call calendar 0.35 delta 7/35 DTE -3.69% / -0.25 / -43.9% (IS 0.17,
  OOS -0.80). Worse CAGR and Sharpe in both halves and without the top 5 weeks (-0.68 vs 0.06).
- Gap-up weeks (QQQ +3%, n 65): calendar median 0.00% (sum 64.7%) vs bull call 1.87% (sum 142.6%); the short 7-DTE call
  caps the move, as feared. Down >3% weeks it loses less (-0.72% vs -2.81% median), but not enough.
- On top of the stack (1x each): stack + calendar 37.95% / 1.64 / -16.9% vs stack + bull call 50.22% / 1.68 / -26.7%;
  lower CAGR and Sharpe, only the drawdown is smaller (smaller risk, not a better leg).
- Ungated: calendar -6.40% / -0.39 vs bull call 6.41% / 0.42. The 4 weekly short credits (56% of the long's cost) do not
  cover the long's decay plus four bid/ask crossings.

Method: `engine/experiments/ideas100b/n07_callcal.py` (+ `_bc.py`); daily loop over QQQ chain_1550 15:50 calls, buy at
the ask / sell at the bid, shorts settle at intrinsic on the 16:00 close, marked at the mid, Friday-to-Friday weekly
returns; strikes by Black-Scholes delta; gate uses the prior close.

```
QQQ 15:50 call chain days: 1750 (2020-01-02 .. 2026-12-17); gate on 68% of days
base: bull call 0.50/0.25 ~30 DTE, gated       CAGR   5.40 Shrp  0.39 DD  -34.53 | IS  0.76 OOS -0.00 | -top5wk  0.06 | worst wk -10.62 | yrs 2020:0.9 2021:0.6 2022:-1.0 2023:1.8 2024:0.7 2025:0.9 2026:-1.7 | positions 68
call calendar 0.35d, 7/35 DTE, gated           CAGR  -3.69 Shrp -0.25 DD  -43.87 | IS  0.17 OOS -0.80 | -top5wk -0.68 | worst wk  -6.45 | yrs 2020:1.9 2021:-0.8 2022:-2.2 2023:0.4 2024:-0.7 2025:0.2 2026:-2.2 | positions 75
  quotes missing (intrinsic used): base 0, calendar 0; calendar shorts per position median 4, short credits / long cost median 56.3%
  base bull call                           QQQ up >3% weeks n 65: median  1.87% sum  142.6% | QQQ down >3% weeks n 51: median -2.81% sum -122.5%
  call calendar                            QQQ up >3% weeks n 65: median  0.00% sum   64.7% | QQQ down >3% weeks n 51: median -0.72% sum  -59.0%
  weekly correlation calendar vs bull call: 0.50
stack + bull call                              CAGR  50.22 Shrp  1.68 DD  -26.71 | IS  2.33 OOS  1.15 | -top5wk  1.46 | worst wk -15.97 | yrs 2020:2.8 2021:1.1 2022:2.9 2023:2.7 2024:0.7 2025:2.1 2026:0.7
stack + call calendar                          CAGR  37.95 Shrp  1.64 DD  -16.86 | IS  2.07 OOS  1.16 | -top5wk  1.41 | worst wk  -9.58 | yrs 2020:3.4 2021:0.2 2022:2.4 2023:1.8 2024:-0.0 2025:2.0 2026:1.4
base bull call, ungated                        CAGR   6.41 Shrp  0.42 DD  -35.01 | IS  0.42 OOS  0.42 | -top5wk  0.16 | worst wk -10.62 | yrs 2020:1.5 2021:0.8 2022:-3.0 2023:1.4 2024:1.4 2025:0.2 2026:-0.5
call calendar, ungated                         CAGR  -6.40 Shrp -0.39 DD  -62.56 | IS -0.12 OOS -0.74 | -top5wk -0.87 | worst wk  -7.98 | yrs 2020:2.3 2021:-0.0 2022:-3.2 2023:-1.0 2024:0.6 2025:-1.5 2026:-1.9
```

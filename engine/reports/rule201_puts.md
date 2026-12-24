# Put pricing after the SEC Rule 201 trigger vs near misses (List 12 idea 21)

Script: `engine/experiments/rule201_puts.py`; raw output: `rule201_puts.txt`.

**Question.** Rule 201 (short-sale price test) switches on when a stock trades 10% below the prior close. It stays on for
the rest of that session and all of the next. With shorting restricted, are puts and put spreads unusually expensive or
cheap compared with declines that stopped just short of the trigger?

**Method.**
- Universe: 116 single names with cached `chain_eod`, 2020-2026. ETFs and split days dropped.
- Events: close-to-close return between -5% and -10%, with an intraday low of -7% or worse.
  - Triggered: low at -10% or below (769 events).
  - Near miss: low between -7% and -10% (2657 events).
  - Both groups share the same close-return band, so the trigger is the difference, not the size of the fall.
- On the event close: ATM put 5-12 DTE, mid / spot / sqrt(DTE), compared with 5 sessions earlier.
- Trade: ATM / 5%-lower put spread bought at ask/bid, held to expiry, settled on the raw close.
- IS < 2024, OOS 2024+.

**Results.**

| group | n | ATM put price jump | win | median | p90 | sum per $ |
|---|---|---|---|---|---|---|
| triggered IS | 352 | +10% | 35% | -100% | +107% | -30% |
| near miss IS | 1392 | +8% | 42% | -95% | +129% | -13% |
| triggered OOS | 417 | +5% | 38% | -100% | +114% | -23% |
| near miss OOS | 1265 | +8% | 37% | -100% | +127% | -22% |

- Spread cost is about 40% of width in every group (triggered 41-42%), so both groups are priced about the same.
- Top 5 triggered wins: MSFT 2026-01-29 +230%, MRK 2025-02-04 +231%, PYPL 2025-07-29 +233%, NFLX 2026-04-17 +256%,
  INTC 2025-07-25 +285%. Without them, triggered sum per $ is -28%.

**Verdict.** Refuted. Put spreads after the trigger are not mispriced in a usable direction.
- The trigger adds only about 2 points to the ATM put jump IS and nothing OOS.
- Buying put spreads loses in both groups. The losses are slightly worse after the trigger IS (-30% vs -13%) and equal
  OOS (-23% vs -22%).
- Selling the spread instead is not an edge either: its sign flips with how many tail days the sample happens to contain.

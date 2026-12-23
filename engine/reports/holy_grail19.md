# 19 stacked daily futures strategies (video SpyfHeZ0cNM, "Here, Have My Holy Grail Trading Strategy"), 2026-12-23: REFUTED

**Claim:** $1.28M on one contract each, 2008-2026, every one of 19 years green, max drawdown $17k.
- 19 simple daily-bar strategies on 13 futures markets.
- The 19 were picked from 42 for the smoothest stacked curve, so the whole window is in-sample, as he says.

**Our test (`engine/experiments/holy_grail19.py`, `holy_grail19.txt`):**
- His exact rules on ETF/ETN proxies, with entry at the next open and stops/targets intrabar (stop first).
- Proxies: ZN IEF, ZB TLT, 6J FXY, corn CORN, soy SOYB, cotton BAL, coffee JO, sugar CANE, CL USO, NG UNG, GC GLD, YM DIA, NQ QQQ.
- Dollar stops become % of a typical contract notional. The NQ/YM point stops use live QQQ x 40.6 and DIA x 100.
- Cost 2 bp a side (commodity ETNs 5 bp). Each strategy holds 1x notional; the stack is their daily sum scaled to 10% vol.
- "edge" = daily return in the market minus the proxy's average daily drift in the same direction.

| # | strategy | n | win | total | top-5% trades / rest | edge bp/d | Sh | 08-16 / 17-23 / 24-26 |
|---|---|---|---|---|---|---|---|---|
| 1 | ZN ema65 cross | 73 | 49% | +5.0% | +5.9 / -0.9 | +0.3 | +0.09 | +0.18 / +0.31 / -0.51 |
| 2 | ZB 5/140 cross | 41 | 34% | -7.1% | +2.9 / -10.0 | -8.3 | -0.30 | -0.22 / -0.55 / -0.11 |
| 3 | yen slope60 long | 65 | 52% | -0.4% | +6.1 / -6.5 | +0.6 | -0.01 | -0.41 / +0.48 / +0.08 |
| 4 | yen inside-bar short | 86 | 50% | +1.9% | +6.9 / -5.1 | -0.4 | +0.05 | -0.09 / +0.20 / +0.14 |
| 5 | corn 4 down closes | 71 | 59% | -0.4% | +12.7 / -13.1 | -0.1 | -0.00 | +0.01 / +0.21 / -0.52 |
| 6 | corn outside short | 69 | 58% | +44.6% | +39.1 / +5.5 | +2.5 | +0.20 | +0.30 / +0.04 / +0.25 |
| 7 | soy 20d breakout | 70 | 27% | -7.3% | +35.0 / -42.3 | -1.6 | -0.06 | -0.03 / -0.05 / -0.11 |
| 8 | soy sma45 short | 47 | 70% | +9.7% | +5.7 / +4.0 | +7.0 | +0.20 | +0.54 / +0.10 / -0.27 |
| 9 | cotton outside long (2017-23) | 28 | 43% | +4.1% | +6.5 / -2.4 | -2.0 | +0.09 | - / +0.09 / - |
| 10 | cotton failed breakout short (2017-23) | 32 | 44% | +10.7% | +6.0 / +4.6 | +17.6 | +0.37 | - / +0.37 / - |
| 11 | coffee ema60 short (2017-23) | 15 | 67% | +5.4% | +5.2 / +0.2 | +26.5 | +0.19 | - / +0.19 / - |
| 12 | sugar 50d breakout | 50 | 72% | +25.6% | +13.1 / +12.5 | +18.1 | +0.30 | +0.33 / +0.20 / +0.74 |
| 13 | crude 70d high | 107 | 58% | +41.3% | +47.4 / -6.0 | +13.2 | +0.32 | +0.13 / +0.39 / +0.56 |
| 14 | crude short dip | 448 | 43% | +50.1% | +129.7 / -79.6 | +5.3 | +0.24 | +0.53 / -0.08 / +0.34 |
| 15 | natgas weak close | 220 | 45% | +110.2% | +135.8 / -25.7 | +26.5 | +0.38 | +0.69 / -0.49 / +0.92 |
| 16 | gold 120d up, chop | 1010 | 52% | +44.6% | +157.1 / -112.4 | -1.9 | +0.23 | +0.08 / +0.20 / +0.69 |
| 17 | Dow rsi30 x 50 | 111 | 56% | +14.9% | +8.2 / +6.6 | +2.7 | +0.37 | +0.69 / +0.02 / -0.11 |
| 18 | Nasdaq FVG long | 114 | 61% | +141.9% | +80.3 / +61.6 | -0.3 | +0.57 | +0.51 / +1.18 / -0.10 |
| 19 | Nasdaq outside short | 124 | 39% | +0.8% | +19.6 / -18.7 | +6.7 | +0.01 | +0.03 / -0.13 / +0.42 |

**Stack:**
- Sh +0.84, CAGR +8.2%, DD -14.6% at 10% vol (2008-16 +1.04, 2017-23 +0.42, 2024-26 +1.14).
- Green years: 16/19 (2008, 2018 and 2023 red), not 19/19.
- Mean pairwise correlation of the 19 is 0.00, so stacking does diversify.

## Tails (no-average-verdicts)
- The top 1% of stack days make 79% of the total P&L. Without them the stack's Sharpe is 0.20.
- Single strategies:
  - The four biggest earners (crude short, natgas, gold, Nasdaq FVG) make all their profit from their top 5% of trades; the rest of their trades are flat or losing (gold: +157% top 5%, -112% rest).
  - The two largest earners have no edge over the drift of simply being in the market: Nasdaq FVG -0.3 bp/day (its Sh 0.57 is QQQ beta at 48% time in market, and 2024-26 is -0.10) and gold -1.9 bp/day.
  - Real per-day edges are confined to small-n trades (sugar 50, cotton 32, coffee 15).
- 4 of 19 are negative even on the window they were selected on; 5 of 19 are negative in 2017-26.

## Verdict
- Refuted as a "holy grail".
- On proxies, the selected-in-sample stack is a Sh 0.84 tail-and-drift portfolio. Without its best 1% of days it is Sh 0.20.
- The 42-to-19 selection on the full window means even that number is optimistic.
- Lesson already known here: uncorrelated streams stack well, but each stream needs its own edge first.
- Nothing to add to our wheel: a Sh 0.84 stream that is mostly commodity tails is far below the mix (Sh 3.0).

## Caveats
- ETFs are not futures: USO/UNG roll drift differs, and stops convert at a fixed typical notional.
- BAL, JO and SGG traded only 2017-2023; CORN starts 2010, SOYB and CANE 2011.
- Prices are not dividend-adjusted (IEF/TLT coupons missing, slightly understating the bond longs).
